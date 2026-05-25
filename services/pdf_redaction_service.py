import fitz


def redact_pdf_text(input_pdf: str, output_pdf: str, detected_values: list):
    doc = fitz.open(input_pdf)

    for page in doc:
        for value in detected_values:
            if not value.strip():
                continue

            areas = page.search_for(value)

            for rect in areas:
                page.add_redact_annot(
                    rect,
                    text="",
                    fill=(0, 0, 0)
                )

        page.apply_redactions()

    doc.save(output_pdf)
    doc.close()
