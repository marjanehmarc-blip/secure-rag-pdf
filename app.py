from fastapi import FastAPI, UploadFile, File, Query
from fastapi.responses import FileResponse

from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine

from recognizers.iban_fr import iban_recognizer

import fitz
import pytesseract
from PIL import Image

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from xml.sax.saxutils import escape

import tempfile
import os
import zipfile
from datetime import datetime

app = FastAPI()

MIN_TEXT_CHARS = 50

provider = NlpEngineProvider(
    conf_file="/app/conf/presidio.yaml"
)

nlp_engine = provider.create_engine()

analyzer = AnalyzerEngine(
    nlp_engine=nlp_engine,
    supported_languages=["fr"]
)

registry = analyzer.registry
registry.add_recognizer(iban_recognizer)

anonymizer = AnonymizerEngine()


def extract_text_from_pdf(pdf_path: str, force_ocr: bool = False):
    doc = fitz.open(pdf_path)
    full_text = []
    debug_pages = []

    for page_num in range(len(doc)):
        page = doc[page_num]

        text = page.get_text("text") or ""
        method = "PDF_TEXT"

        should_ocr = force_ocr or len(text.strip()) < MIN_TEXT_CHARS

        if should_ocr:
            method = "OCR_TESSERACT"

            pix = page.get_pixmap(dpi=300)
            img_path = f"/tmp/page_{page_num}.png"
            pix.save(img_path)

            image = Image.open(img_path)

            text = pytesseract.image_to_string(
                image,
                lang="fra"
            ) or ""

            os.remove(img_path)

        debug_pages.append({
            "page": page_num + 1,
            "method": method,
            "chars": len(text),
            "preview": text[:300].replace("\n", " ")
        })

        full_text.append(text)

    doc.close()

    return "\n\n".join(full_text), debug_pages


def create_pdf(text: str, output_path: str):
    doc = SimpleDocTemplate(output_path)
    styles = getSampleStyleSheet()
    story = []

    if not text or not text.strip():
        story.append(
            Paragraph("Aucun texte extrait ou anonymisé.", styles["BodyText"])
        )
    else:
        for line in text.splitlines():
            safe_line = escape(line.strip())

            if safe_line:
                story.append(Paragraph(safe_line, styles["BodyText"]))
                story.append(Spacer(1, 6))
            else:
                story.append(Spacer(1, 10))

    doc.build(story)


def create_debug_report(
    output_path: str,
    filename: str,
    extracted_text: str,
    anonymized_text: str,
    analyzer_results,
    page_debug,
    force_ocr: bool
):
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("DEBUG REPORT - PDF ANONYMIZATION\n")
        f.write("=" * 80 + "\n\n")

        f.write(f"Date: {datetime.now().isoformat()}\n")
        f.write(f"Input file: {filename}\n")
        f.write(f"Force OCR: {force_ocr}\n")
        f.write(f"Min text chars before OCR: {MIN_TEXT_CHARS}\n")
        f.write(f"Extracted text length: {len(extracted_text or '')} chars\n")
        f.write(f"Anonymized text length: {len(anonymized_text or '')} chars\n")
        f.write(f"Detections count: {len(analyzer_results)}\n\n")

        f.write("PAGE EXTRACTION DETAILS\n")
        f.write("-" * 80 + "\n")

        for page in page_debug:
            f.write(f"Page {page['page']}\n")
            f.write(f"  Method: {page['method']}\n")
            f.write(f"  Characters extracted: {page['chars']}\n")
            f.write(f"  Preview: {page['preview']}\n\n")

        f.write("\nDETECTIONS\n")
        f.write("-" * 80 + "\n")

        if not analyzer_results:
            f.write("No entities detected.\n\n")
        else:
            for idx, r in enumerate(analyzer_results, start=1):
                original_value = extracted_text[r.start:r.end]
                proposed_value = f"<{r.entity_type}>"

                f.write(f"[{idx}] Entity: {r.entity_type}\n")
                f.write(f"    Score: {round(r.score, 4)}\n")
                f.write(f"    Position: start={r.start}, end={r.end}\n")
                f.write(f"    Original: {original_value}\n")
                f.write(f"    Proposed anonymization: {proposed_value}\n\n")

        f.write("\nEXTRACTED TEXT PREVIEW\n")
        f.write("-" * 80 + "\n")
        f.write((extracted_text or "")[:5000])
        f.write("\n\n")

        f.write("\nANONYMIZED TEXT PREVIEW\n")
        f.write("-" * 80 + "\n")
        f.write((anonymized_text or "")[:5000])
        f.write("\n")


@app.post("/anonymize_pdf")
async def anonymize_pdf(
    file: UploadFile = File(...),
    force_ocr: bool = Query(
        default=False,
        description="Force OCR on every page, useful for scanned/image PDFs"
    )
):
    workdir = tempfile.mkdtemp()

    input_pdf = os.path.join(workdir, "input.pdf")
    output_pdf = os.path.join(workdir, "anonymized.pdf")
    debug_txt = os.path.join(workdir, "debug_report.txt")
    output_zip = os.path.join(workdir, "anonymization_result.zip")

    with open(input_pdf, "wb") as f:
        f.write(await file.read())

    text, page_debug = extract_text_from_pdf(
        input_pdf,
        force_ocr=force_ocr
    )

    results = analyzer.analyze(
        text=text,
        language="fr",
        score_threshold=0.75
    )

    anonymized = anonymizer.anonymize(
        text=text,
        analyzer_results=results
    )

    create_pdf(anonymized.text, output_pdf)

    create_debug_report(
        output_path=debug_txt,
        filename=file.filename,
        extracted_text=text,
        anonymized_text=anonymized.text,
        analyzer_results=results,
        page_debug=page_debug,
        force_ocr=force_ocr
    )

    with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as zipf:
        zipf.write(output_pdf, arcname="anonymized.pdf")
        zipf.write(debug_txt, arcname="debug_report.txt")

    return FileResponse(
        output_zip,
        media_type="application/zip",
        filename="anonymization_result.zip"
    )
