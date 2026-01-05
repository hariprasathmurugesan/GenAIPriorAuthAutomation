import json
from typing import Dict, Any
from pathlib import Path
from datetime import datetime

# Optional: uncomment when you wire real parsers
# from some_x12_lib import X12Parser
# import pypdf
# from PIL import Image
# import pytesseract
# from pdf2image import convert_from_path


# ---------------------------------------------------------
# INPUT TYPE DETECTION
# ---------------------------------------------------------
def detect_input_type(raw_input: Any) -> str:
    """
    Detects whether the input is:
    - EDI 278 file path (.edi)
    - EDI 278 raw text (starts with ISA or contains ST*278)
    - Portal JSON (dict with member/provider/request)
    - Fax OCR text (string without EDI structure)
    - FHIR JSON (dict with 'resourceType')
    - PDF clinical note (.pdf)
    - Fax image/PDF (.tif/.tiff/.png/.jpg/.jpeg/.pdf)
    """
    # File path cases
    if isinstance(raw_input, str):
        lower = raw_input.lower()
        if lower.endswith(".edi"):
            return "edi_278_file"
        if lower.endswith(".pdf"):
            # you can distinguish fax_pdf vs pdf_note via context/flag later
            return "pdf_note"
        if lower.endswith((".tif", ".tiff", ".png", ".jpg", ".jpeg")):
            return "fax_image"

    # Raw EDI text
    if isinstance(raw_input, str):
        if raw_input.startswith("ISA") or "ST*278" in raw_input:
            return "edi_278_text"
        else:
            return "fax_ocr_text"

    # JSON-like dict
    if isinstance(raw_input, dict):
        if "resourceType" in raw_input:
            return "fhir"
        if "member" in raw_input and "provider" in raw_input:
            return "portal_json"

    raise ValueError("Unknown input type")


# ---------------------------------------------------------
# 1. EDI 278 PARSER (SKELETON FOR REAL PARSER)
# ---------------------------------------------------------
def parse_edi_278_text(edi_text: str) -> Dict[str, Any]:
    """
    TODO: Replace with a real X12 278 parser.
    For now, returns a mocked structure.
    """
    # Example of where real parsing would go:
    # parser = X12Parser()
    # doc = parser.parse(edi_text)
    # ...extract NM1, HI, SV1, PWK, etc...

    member = {
        "id": "M999",
        "age": 50,
    }

    provider = {
        "npi": "1112223333",
        "name": "EDI Provider",
    }

    request = {
        "procedure": "MRI Lumbar Spine",
        "cpt": "72148",
        "diagnosis": "M54.5",
        "notes": "Clinical info referenced in PWK segment. Chronic back pain.",
    }

    return {
        "source": "edi_278",
        "member": member,
        "provider": provider,
        "request": request,
        "attachments": [],
        "provenance": {
            "timestamp": datetime.utcnow().isoformat(),
            "parser": "parse_edi_278_text",
        },
        "confidence": 0.8,
    }


def parse_edi_278_file(path: str) -> Dict[str, Any]:
    edi_text = Path(path).read_text()
    result = parse_edi_278_text(edi_text)
    result["provenance"]["file_path"] = str(path)
    return result


# ---------------------------------------------------------
# 2. PORTAL JSON PARSER
# ---------------------------------------------------------
def parse_portal_json(data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "source": "portal_json",
        "member": data.get("member", {}),
        "provider": data.get("provider", {}),
        "request": data.get("request", {}),
        "attachments": data.get("attachments", []),
        "provenance": {
            "timestamp": datetime.utcnow().isoformat(),
            "parser": "parse_portal_json",
        },
        "confidence": 0.9,
    }


# ---------------------------------------------------------
# 3. FAX OCR (TEXT) PARSER
# ---------------------------------------------------------
def parse_fax_ocr_text(text: str) -> Dict[str, Any]:
    return {
        "source": "fax_ocr_text",
        "member": {"id": "UNKNOWN", "age": None},
        "provider": {"npi": "UNKNOWN", "name": "Fax Provider"},
        "request": {
            "procedure": "UNKNOWN",
            "cpt": None,
            "diagnosis": None,
            "notes": text,
        },
        "attachments": [],
        "provenance": {
            "timestamp": datetime.utcnow().isoformat(),
            "parser": "parse_fax_ocr_text",
        },
        "confidence": 0.6,
    }


# ---------------------------------------------------------
# 4. FAX OCR (FILE) PIPELINE
# ---------------------------------------------------------
def ocr_image(path: str) -> str:
    # img = Image.open(path)
    # text = pytesseract.image_to_string(img)
    # return text
    return f"OCR_TEXT_FROM_IMAGE({path})  # TODO: implement pytesseract"


def ocr_pdf_fax(path: str) -> str:
    # pages = convert_from_path(path)
    # texts = [pytesseract.image_to_string(page) for page in pages]
    # return "\n\n".join(texts)
    return f"OCR_TEXT_FROM_PDF({path})  # TODO: implement pdf2image + pytesseract"


def parse_fax_file(path: str) -> Dict[str, Any]:
    lower = path.lower()
    if lower.endswith((".tif", ".tiff", ".png", ".jpg", ".jpeg")):
        text = ocr_image(path)
    elif lower.endswith(".pdf"):
        text = ocr_pdf_fax(path)
    else:
        raise ValueError(f"Unsupported fax file type: {path}")

    return {
        "source": "fax_ocr_file",
        "member": {"id": "UNKNOWN", "age": None},
        "provider": {"npi": "UNKNOWN", "name": "Fax Provider"},
        "request": {
            "procedure": "UNKNOWN",
            "cpt": None,
            "diagnosis": None,
            "notes": text,
        },
        "attachments": [path],
        "provenance": {
            "timestamp": datetime.utcnow().isoformat(),
            "parser": "parse_fax_file",
            "file_path": str(path),
        },
        "confidence": 0.5,
    }


# ---------------------------------------------------------
# 5. PDF CLINICAL NOTE EXTRACTOR
# ---------------------------------------------------------
def extract_text_from_pdf(path: str) -> str:
    # reader = pypdf.PdfReader(path)
    # chunks = []
    # for page in reader.pages:
    #     text = page.extract_text() or ""
    #     chunks.append(text)
    # return "\n\n".join(chunks)
    return f"TEXT_EXTRACTED_FROM_PDF({path})  # TODO: implement pypdf"


def parse_pdf_clinical_note(path: str) -> Dict[str, Any]:
    text = extract_text_from_pdf(path)

    return {
        "source": "pdf_clinical_note",
        "member": {"id": "UNKNOWN", "age": None},
        "provider": {"npi": "UNKNOWN", "name": "Unknown Provider"},
        "request": {
            "procedure": "UNKNOWN",
            "cpt": None,
            "diagnosis": None,
            "notes": text,
        },
        "attachments": [path],
        "provenance": {
            "timestamp": datetime.utcnow().isoformat(),
            "parser": "parse_pdf_clinical_note",
            "file_path": str(path),
        },
        "confidence": 0.7,
    }


# ---------------------------------------------------------
# 6. FHIR REQUEST PARSER
# ---------------------------------------------------------
def parse_fhir_request(fhir: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "source": "fhir",
        "member": {
            "id": fhir.get("subject", {}).get("reference", "UNKNOWN"),
            "age": None,
        },
        "provider": {
            "npi": fhir.get("requester", {}).get("identifier", {}).get("value", "UNKNOWN"),
            "name": fhir.get("requester", {}).get("display", "FHIR Provider"),
        },
        "request": {
            "procedure": fhir.get("code", {}).get("text", "UNKNOWN"),
            "cpt": None,
            "diagnosis": None,
            "notes": fhir.get("note", [{}])[0].get("text", ""),
        },
        "attachments": [],
        "provenance": {
            "timestamp": datetime.utcnow().isoformat(),
            "parser": "parse_fhir_request",
        },
        "confidence": 0.85,
    }


# ---------------------------------------------------------
# NORMALIZER (MAIN ENTRY POINT)
# ---------------------------------------------------------
def normalize_to_structured_request(raw_input: Any) -> Dict[str, Any]:
    input_type = detect_input_type(raw_input)

    if input_type == "edi_278_file":
        return parse_edi_278_file(raw_input)

    if input_type == "edi_278_text":
        return parse_edi_278_text(raw_input)

    if input_type == "portal_json":
        return parse_portal_json(raw_input)

    if input_type == "fax_ocr_text":
        return parse_fax_ocr_text(raw_input)

    if input_type in ("fax_image", "fax_pdf"):
        return parse_fax_file(raw_input)

    if input_type == "pdf_note":
        return parse_pdf_clinical_note(raw_input)

    if input_type == "fhir":
        return parse_fhir_request(raw_input)

    raise ValueError(f"Unsupported input type: {input_type}")
