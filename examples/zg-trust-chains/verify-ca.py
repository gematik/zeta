# This script verifies a passed certificate chain against TSL and root CA lists, 
# which are assumed to contain trusted TI certificates.
# Usage: python verify-ca.py <chain.pem> <tsl.xml> <roots.json>
import base64
import binascii
import json
import re
import ssl
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


PEM_CERT = re.compile(
    r"-----BEGIN CERTIFICATE-----\s*(.*?)\s*-----END CERTIFICATE-----",
    re.DOTALL,
)
SKI = re.compile(
    r"X509v3 Subject Key Identifier:\s*\n\s*"
    r"((?:[0-9A-Fa-f]{2}:)*[0-9A-Fa-f]{2})\s*(?:\n|$)"
)
NS = {"tsl": "http://uri.etsi.org/02231/v2#"}


def base64_cert_to_string(value, source):
    if not isinstance(value, str):
        raise ValueError(f"{source}: certificate must be a base64 string")
    try:
        return base64.b64decode("".join(value.split()), validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError(f"{source}: invalid certificate encoding") from exc


def extract_subject_key_identifier_from_der_cert(der):
    result = subprocess.run(
        ["openssl", "x509", "-inform", "DER", "-noout", "-ext", "subjectKeyIdentifier"],
        input=der,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"OpenSSL could not read certificate: {detail}")
    match = SKI.search(result.stdout.decode("ascii"))
    if not match:
        raise ValueError("certificate has no subject key identifier")
    return match.group(1).replace(":", "").upper()


def read_chain_as_ski_der_dictionary(path):
    text = Path(path).read_text(encoding="ascii")
    matches = list(PEM_CERT.finditer(text))
    remainder = PEM_CERT.sub("", text)
    if len(matches) != 2 or remainder.strip():
        raise ValueError("input must contain exactly two PEM certificates and no other data")
    certificates = {}
    for index, match in enumerate(matches, 1):
        source = f"input certificate {index}"
        der = base64_cert_to_string(match.group(1), source)
        try:
            identifier = extract_subject_key_identifier_from_der_cert(der)
        except ValueError as exc:
            raise ValueError(f"{source}: {exc}") from exc
        if identifier in certificates:
            raise ValueError("input certificates have identical subject key identifiers")
        certificates[identifier] = der
    return certificates


def extract_cas_from_tsl(path):
    root = ET.parse(path).getroot()
    if root.tag != f"{{{NS['tsl']}}}TrustServiceStatusList":
        raise ValueError(f"{path}: unexpected TSL root element")
    for certificate in root.findall(
        "./tsl:TrustServiceProviderList/tsl:TrustServiceProvider/"
        "tsl:TSPServices/tsl:TSPService/tsl:ServiceInformation/"
        "tsl:ServiceDigitalIdentity/tsl:DigitalId/tsl:X509Certificate",
        NS,
    ):
        yield base64_cert_to_string(certificate.text, str(path))


def extract_root_cas_from_roots(path):
    with open(path, encoding="utf-8") as file:
        entries = json.load(file)
    if not isinstance(entries, list):
        raise ValueError(f"{path}: expected an array of root entries")
    for entry in entries:
        if not isinstance(entry, dict) or "cert" not in entry:
            raise ValueError(f"{path}: root entry is missing its cert field")
        yield base64_cert_to_string(entry["cert"], str(path))


def find_certs_in(certificates, targets):
    found = set()
    for certificate in certificates:
        identifier = extract_subject_key_identifier_from_der_cert(certificate)
        if identifier in targets and certificate == targets[identifier]:
            found.add(identifier)
            if found == targets.keys():
                break
    return found


def validate_chain(intermediate, root):
    with tempfile.TemporaryDirectory() as directory:
        intermediate_path = Path(directory) / "intermediate.pem"
        root_path = Path(directory) / "root.pem"
        intermediate_path.write_text(ssl.DER_cert_to_PEM_cert(intermediate), encoding="ascii")
        root_path.write_text(ssl.DER_cert_to_PEM_cert(root), encoding="ascii")
        result = subprocess.run(
            [
                "openssl", "verify", "-trusted", str(root_path),
                "-check_ss_sig", "-x509_strict", str(intermediate_path),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        if result.returncode:
            detail = (result.stderr or result.stdout).strip()
            raise ValueError(f"chain validation failed (exit {result.returncode}): {detail}")


def main():
    print(
        "WARNING: The verification assumes that the passed TSL and roots.json files are valid and contain only trusted certificates.",
        file=sys.stderr,
    )
    chain_path, tsl_path, roots_path = sys.argv[1:]
    certificates = read_chain_as_ski_der_dictionary(chain_path)

    try:
        intermediates = find_certs_in(extract_cas_from_tsl(tsl_path), certificates)        
        if not intermediates:
            raise ValueError("no intermediate certificates match the TSL")
    except ValueError as exc:
        raise ValueError(f"TSL {tsl_path}: {exc}") from exc
    try:
        roots = find_certs_in(extract_root_cas_from_roots(roots_path), certificates)        
        if not roots:
            raise ValueError("no root certificates match the roots.json")
    except ValueError as exc:
        raise ValueError(f"root list {roots_path}: {exc}") from exc    
    assignments = [
        (intermediate, root)
        for intermediate in intermediates
        for root in roots
        if intermediate != root
    ]
    if len(assignments) != 1:
        raise ValueError("could not uniquely identify distinct intermediate and root certificates")

    intermediate, root = assignments[0]
    validate_chain(certificates[intermediate], certificates[root])
    print(f"Intermediate certificates matching TSL: {intermediates}")
    print(f"Root certificates matching roots.json: {roots}")
    print("Certificate chain validated.")


try:
    main()
except (OSError, UnicodeError, ValueError, ET.ParseError) as exc:
    print(f"Error: {exc}", file=sys.stderr)
    sys.exit(1)
