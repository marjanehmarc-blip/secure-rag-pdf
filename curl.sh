#!/bin/bash
#
curl -X POST \
  -F "file=@Devis.pdf" \
  http://localhost:8000/anonymize_pdf \
  --output anonymized.zip
