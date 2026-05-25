from fastapi import FastAPI, UploadFile, File, Query
from fastapi.responses import FileResponse

from services.faker_service import FakerService
from services.pdf_redaction_service import redact_pdf_text

import fitz
import pytesseract
from PIL import Image

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from xml.sax.saxutils import escape

import tempfile
import os
import re
import zipfile
import yaml
from datetime import datetime
from dataclasses import dataclass

app = FastAPI()

CONF_DIR = "/app/conf"
ANON_CONF = f"{CONF_DIR}/anonymizer.yaml"
REGEX_CONF = f"{CONF_DIR}/regex_patterns.yaml"


@dataclass
class Detection:
    entity_type: str
    start: int
    end: int
    score: float
    original: str
    replacement: str
    recognizer: str


def load_yaml(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


anonymizer_config = load_yaml(ANON_CONF)
regex_config = load_yaml(REGEX_CONF)

score_threshold = float(anonymizer_config.get("score_threshold", 0.90))
enabled_entities = set(anonymizer_config.get("enabled_entities", []))
ocr_config = anonymizer_config.get("ocr", {})
MIN_TEXT_CHARS = int(ocr_config.get("min_text_chars", 50))

faker_config = anonymizer_config.get("faker", {})
faker_service = FakerService(
    enabled=bool(faker_config.get("enabled", False)),
    locale=faker_config.get("locale", "fr_FR")
)


def extract_text_from_pdf(pdf_path: str, force_ocr: bool = False):
    doc = fitz.open(pdf_path)
    full_text = []
    debug_pages = []
    used_ocr = False

    for page_num in range(len(doc)):
        page = doc[page_num]

        text = page.get_text("text") or ""
        method = "PDF_TEXT"

        should_ocr = force_ocr or len(text.strip()) < MIN_TEXT_CHARS

        if should_ocr:
            used_ocr = True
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

    return "\n\n".join(full_text), debug_pages, used_ocr


def detect_entities(text: str) -> list[Detection]:
    detections = []

    for pattern_cfg in regex_config.get("patterns", []):
        entity = pattern_cfg["entity"]

        if enabled_entities and entity not in enabled_entities:
            continue

        score = float(pattern_cfg.get("score", 0.90))

        if score < score_threshold:
            continue

        regex = pattern_cfg["regex"]

        for match in re.finditer(regex, text, flags=re.MULTILINE | re.UNICODE):
            original = match.group(0)
            replacement = faker_service.replacement_for(entity)

            detections.append(
                Detection(
                    entity_type=entity,
                    start=match.start(),
                    end=match.end(),
                    score=score,
                    original=original,
                    replacement=replacement,
                    recognizer=pattern_cfg.get("name", "unknown")
                )
            )

    return merge_overlapping_detections(detections)


def merge_overlapping_detections(detections: list[Detection]) -> list[Detection]:
    sorted_detections = sorted(
        detections,
        key=lambda d: (d.start, -(d.end - d.start), -d.score)
    )

    merged = []

    for det in sorted_detections:
        overlap = False

        for existing in merged:
            if not (det.end <= existing.start or det.start >= existing.end):
                overlap = True
                break

        if not overlap:
            merged.append(det)

    return sorted(merged, key=lambda d: d.start)


def anonymize_text(text: str, detections: list[Detection]) -> str:
    anonymized = text

    for det in sorted(detections, key=lambda d: d.start, reverse=True):
        anonymized = (
            anonymized[:det.start]
            + det.replacement
            + anonymized[det.end:]
        )

    return anonymized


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
    detections: list[Detection],
    page_debug,
    force_ocr: bool,
    used_ocr: bool,
    pdf_mode: str
):
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("DEBUG REPORT - PDF ANONYMIZATION V3 LIGHT REGEX FR\n")
        f.write("=" * 80 + "\n\n")

        f.write(f"Date: {datetime.now().isoformat()}\n")
        f.write(f"Input file: {filename}\n")
        f.write(f"Force OCR: {force_ocr}\n")
        f.write(f"Used OCR: {used_ocr}\n")
        f.write(f"PDF output mode: {pdf_mode}\n")
        f.write(f"Score threshold: {score_threshold}\n")
        f.write(f"Faker enabled: {faker_service.enabled}\n")
        f.write(f"Extracted text length: {len(extracted_text or '')} chars\n")
        f.write(f"Anonymized text length: {len(anonymized_text or '')} chars\n")
        f.write(f"Detections count: {len(detections)}\n\n")

        f.write("PAGE EXTRACTION DETAILS\n")
        f.write("-" * 80 + "\n")

        for page in page_debug:
            f.write(f"Page {page['page']}\n")
            f.write(f"  Method: {page['method']}\n")
            f.write(f"  Characters extracted: {page['chars']}\n")
            f.write(f"  Preview: {page['preview']}\n\n")

        f.write("\nDETECTIONS\n")
        f.write("-" * 80 + "\n")

        if not detections:
            f.write("No entities detected.\n\n")
        else:
            for idx, det in enumerate(detections, start=1):
                f.write(f"[{idx}] Entity: {det.entity_type}\n")
                f.write(f"    Recognizer: {det.recognizer}\n")
                f.write(f"    Score: {round(det.score, 4)}\n")
                f.write(f"    Position: start={det.start}, end={det.end}\n")
                f.write(f"    Original: {det.original}\n")
                f.write(f"    Proposed anonymization: {det.replacement}\n\n")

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
    force_ocr: bool = Query(default=False)
):
    workdir = tempfile.mkdtemp()

    input_pdf = os.path.join(workdir, "input.pdf")
    output_pdf = os.path.join(workdir, "anonymized.pdf")
    debug_txt = os.path.join(workdir, "debug_report.txt")
    output_zip = os.path.join(workdir, "anonymization_result.zip")

    with open(input_pdf, "wb") as f:
        f.write(await file.read())

    text, page_debug, used_ocr = extract_text_from_pdf(
        input_pdf,
        force_ocr=force_ocr
    )

    detections = detect_entities(text)
    anonymized_text = anonymize_text(text, detections)

    detected_values = [d.original for d in detections if d.original.strip()]

    if not used_ocr:
        pdf_mode = "PDF_TEXT_REDACTION_LAYOUT_PRESERVED"
        redact_pdf_text(input_pdf, output_pdf, detected_values)
    else:
        pdf_mode = "OCR_FALLBACK_REBUILT_PDF"
        create_pdf(anonymized_text, output_pdf)

    create_debug_report(
        output_path=debug_txt,
        filename=file.filename,
        extracted_text=text,
        anonymized_text=anonymized_text,
        detections=detections,
        page_debug=page_debug,
        force_ocr=force_ocr,
        used_ocr=used_ocr,
        pdf_mode=pdf_mode
    )

    with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as zipf:
        zipf.write(output_pdf, arcname="anonymized.pdf")
        zipf.write(debug_txt, arcname="debug_report.txt")

    return FileResponse(
        output_zip,
        media_type="application/zip",
        filename="anonymization_result.zip"
    )
