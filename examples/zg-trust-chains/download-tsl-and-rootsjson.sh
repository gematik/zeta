# This script downloads the roots.json and ECC-RSA_TSL.xml files from the specified URLs
# Cf. https://gemspec.gematik.de/docs/gemSpec/gemSpec_TSL/gemSpec_TSL_V1.25.0/#A_17680-02
#!/bin/bash
ROOTS_JSON_URL="https://download.tsl.ti-dienste.de/ECC/ROOT-CA/roots.json"
TSL_URL="https://download.tsl.ti-dienste.de/ECC/ECC-RSA_TSL.xml"
curl -O $ROOTS_JSON_URL
curl -O $TSL_URL