#!/bin/bash
#
curl -X POST \
  -F "file=@Facture.pdf" \
  http://localhost:8000/anonymize_pdf \
  --output anonymized_facture.zip
