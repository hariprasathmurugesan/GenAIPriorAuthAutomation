from typing import Dict
from x12_edi_tools.x12_parser import X12Parser  # from x12-edi-tools

def parse_edi_278_file(path: str) -> Dict:
    """
    Parse an EDI 278 file from disk and return a normalized dict.
    """
    parser = X12Parser()
    parsed = parser.parse(path)

    # This structure depends on the library's representation.
    # We'll assume a simple dict-like structure for the 278 transaction.
    # You will likely refine this once you inspect real parsed output.

    # Find the 278 transaction set
    transactions = parsed.get("transactions", [])
    tx_278 = next((t for t in transactions if t.get("transaction_set_identifier_code") == "278"), None)

    if not tx_278:
        raise ValueError("No 278 transaction found in EDI file")

    # Very simplified extraction – you will refine this with real data:
    member_id = "UNKNOWN"
    member_age = None
    provider_npi = "UNKNOWN"
    provider_name = "UNKNOWN"
    diagnosis_code = None
    procedure_code = None
    notes = ""

    segments = tx_278.get("segments", [])

    for seg in segments:
        seg_id = seg.get("id")

        # NM1*IL = Subscriber (member)
        if seg_id == "NM1" and seg.get("entity_identifier_code") == "IL":
            member_id = seg.get("identification_code", member_id)

        # DMG = Demographic (age, DOB)
        if seg_id == "DMG":
            # This is simplified; real mapping depends on format
            member_age = seg.get("age", member_age)

        # NM1*71 or 72 = Provider
        if seg_id == "NM1" and seg.get("entity_identifier_code") in ("71", "72"):
            provider_name = seg.get("name_last_or_organization_name", provider_name)
            provider_npi = seg.get("identification_code", provider_npi)

        # HI = Diagnosis
        if seg_id == "HI" and not diagnosis_code:
            diagnosis_code = seg.get("diagnosis_code", None)

        # SV1/SV2 = Service line (procedure)
        if seg_id in ("SV1", "SV2") and not procedure_code:
            procedure_code = seg.get("procedure_code", None)

        # NTE = Notes
        if seg_id == "NTE":
            text = seg.get("note_text", "")
            notes += f"{text} "

    return {
        "member": {
            "id": member_id,
            "age": member_age,
        },
        "provider": {
            "npi": provider_npi,
            "name": provider_name,
        },
        "request": {
            "procedure": "UNKNOWN" if not procedure_code else "Procedure from 278",
            "cpt": procedure_code,
            "diagnosis": diagnosis_code,
            "notes": notes.strip() or "No clinical notes in 278; see attachments/PWK.",
        },
    }
