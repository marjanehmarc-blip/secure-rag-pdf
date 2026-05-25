curl -X POST \
  -F "file=@Devis.pdf" \
  "http://localhost:8000/anonymize_pdf?force_ocr=true" \
  --output anonymization_result.zip
