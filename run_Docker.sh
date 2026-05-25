#!/bin/bash
#
docker run -p 8000:8000 -v $(pwd)/conf:/app/conf secure-pdf-anonymizer
