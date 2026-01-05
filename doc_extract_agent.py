from textwrap import dedent
from pa_prior_auth_poc.src.agents.llm_factory import get_llm
import json
import re

llm = get_llm()

NORMALIZE_SYSTEM_PROMPT = """
You are a clinical documentation assistant.
Rewrite the following clinical note into a clear, concise, standardized summary.
Preserve all clinically relevant details, but remove redundancy and noise.
Return ONLY the rewritten note, no extra commentary.
"""

NORMALIZE_USER_PROMPT = """
Original clinical note:
\"\"\"{notes}\"\"\"
"""

EXTRACTION_SYSTEM_PROMPT = """
You are a clinical information extraction assistant for a health plan's prior authorization team.
Extract ONLY the requested fields from the clinical note.

Return a JSON object with the following keys:
- pain_duration_weeks: integer
- conservative_therapy: boolean
- radicular_symptoms: boolean
- prior_mri_6mo: boolean
"""

EXTRACTION_USER_PROMPT = """
Clinical note:
\"\"\"{notes}\"\"\"

Extract the fields as JSON.
"""


def clean_json(raw: str) -> str:
    return re.sub(r"```json|```", "", raw, flags=re.IGNORECASE).strip()


def doc_extract_agent(state):
    original_notes = state["structured_request"]["request"].get("notes", "")

    # 1) Normalize the note
    normalize_prompt = (
        dedent(NORMALIZE_SYSTEM_PROMPT)
        + "\n"
        + NORMALIZE_USER_PROMPT.format(notes=original_notes)
    )
    norm_response = llm.invoke(normalize_prompt)
    if hasattr(norm_response, "content"):
        normalized_note = norm_response.content
    else:
        normalized_note = str(norm_response)

    state["normalized_note"] = normalized_note

    # 2) Extract clinical facts from normalized note
    extract_prompt = (
        dedent(EXTRACTION_SYSTEM_PROMPT)
        + "\n"
        + EXTRACTION_USER_PROMPT.format(notes=normalized_note)
    )

    response = llm.invoke(extract_prompt)

    if hasattr(response, "content"):
        raw = response.content
    else:
        raw = str(response)

    state["raw_extraction"] = raw

    cleaned = clean_json(raw)

    try:
        extracted = json.loads(cleaned)
    except Exception:
        extracted = {
            "pain_duration_weeks": 0,
            "conservative_therapy": False,
            "radicular_symptoms": False,
            "prior_mri_6mo": False,
        }

    state["clinical_facts"] = extracted
    return state
