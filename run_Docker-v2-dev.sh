#!/bin/bash
#
docker run --rm \
  -p 8000:8000 \
  -v $(pwd)/conf:/app/conf \
  secure-pdf-anonymizer:v2-dev
