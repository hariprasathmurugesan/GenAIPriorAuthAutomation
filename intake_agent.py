from datetime import datetime
from typing import Any, Dict


def parse_portal_json(raw: Dict[str, Any]) -> Dict[str, Any]:
    raw["provenance"] = {
        "timestamp": datetime.utcnow().isoformat(),
        "parser": "parse_portal_json"
    }
    raw.setdefault("confidence", 0.9)
    return raw


def parse_edi_278(raw_text: str) -> Dict[str, Any]:
    return {
        "source": "edi_278",
        "member": {"id": "UNKNOWN", "age": None},
        "provider": {"npi": None, "name": None},
        "request": {
            "procedure": "UNKNOWN",
            "cpt": None,
            "diagnosis": None,
            "notes": raw_text
        },
        "attachments": [],
        "provenance": {
            "timestamp": datetime.utcnow().isoformat(),
            "parser": "parse_edi_278"
        },
        "confidence": 0.6
    }


def parse_pdf_text(text: str) -> Dict[str, Any]:
    return {
        "source": "pdf_clinical_note",
        "member": {"id": "UNKNOWN", "age": None},
        "provider": {"npi": None, "name": None},
        "request": {
            "procedure": "UNKNOWN",
            "cpt": None,
            "diagnosis": None,
            "notes": text
        },
        "attachments": [],
        "provenance": {
            "timestamp": datetime.utcnow().isoformat(),
            "parser": "parse_pdf_text"
        },
        "confidence": 0.5
    }


def parse_txt_text(text: str) -> Dict[str, Any]:
    return {
        "source": "txt_clinical_note",
        "member": {"id": "UNKNOWN", "age": None},
        "provider": {"npi": None, "name": None},
        "request": {
            "procedure": "UNKNOWN",
            "cpt": None,
            "diagnosis": None,
            "notes": text
        },
        "attachments": [],
        "provenance": {
            "timestamp": datetime.utcnow().isoformat(),
            "parser": "parse_txt_text"
        },
        "confidence": 0.45
    }


def parse_raw_text(text: str) -> Dict[str, Any]:
    return {
        "source": "raw_text",
        "member": {"id": "UNKNOWN", "age": None},
        "provider": {"npi": None, "name": None},
        "request": {
            "procedure": "UNKNOWN",
            "cpt": None,
            "diagnosis": None,
            "notes": text
        },
        "attachments": [],
        "provenance": {
            "timestamp": datetime.utcnow().isoformat(),
            "parser": "parse_raw_text"
        },
        "confidence": 0.4
    }


def intake_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    raw_request = state.get("raw_request")
    source_type = state.get("source_type")

    if isinstance(raw_request, dict):
        structured = parse_portal_json(raw_request)

    elif source_type == "edi_278":
        structured = parse_edi_278(raw_request)

    elif source_type == "pdf_clinical_note":
        structured = parse_pdf_text(raw_request)

    elif source_type == "txt_clinical_note":
        structured = parse_txt_text(raw_request)

    else:
        structured = parse_raw_text(str(raw_request))

    state["structured_request"] = structured
    return state
