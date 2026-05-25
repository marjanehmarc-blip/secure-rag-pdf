import fitz


def redact_pdf_text(input_pdf: str, output_pdf: str, detected_values: list[str]):
    doc = fitz.open(input_pdf)

    unique_values = sorted(
        set(v.strip() for v in detected_values if v and v.strip()),
        key=len,
        reverse=True
    )

    for page in doc:
        for value in unique_values:
            areas = page.search_for(value)

            for rect in areas:
                page.add_redact_annot(
                    rect,
                    text="",
                    fill=(0, 0, 0)
                )

        page.apply_redactions()

    doc.save(output_pdf, garbage=4, deflate=True)
    doc.close()
