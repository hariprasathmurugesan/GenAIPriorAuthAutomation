from typing import TypedDict, Dict, Any
from langgraph.graph import StateGraph, END

from pa_prior_auth_poc.src.agents.intake_agent import intake_agent
from pa_prior_auth_poc.src.agents.doc_extract_agent import doc_extract_agent
from pa_prior_auth_poc.src.agents.guideline_agent import guideline_agent
from pa_prior_auth_poc.src.agents.decision_agent import decision_agent


class PAState(TypedDict, total=False):
    raw_request: Any
    source_type: str
    structured_request: Dict[str, Any]
    normalized_note: str
    clinical_facts: Dict[str, Any]
    guideline_eval: Dict[str, Any]
    decision: Dict[str, Any]
    raw_extraction: str
    summary: str
    recommendation: str
    appeal_letter: str
    confidence: Dict[str, float]
    provider_letter: str
    member_letter: str
    letter_language: str
    member_letter_language: str


workflow = StateGraph(PAState)

workflow.add_node("intake", intake_agent)
workflow.add_node("extract", doc_extract_agent)
workflow.add_node("guideline", guideline_agent)
workflow.add_node("decision", decision_agent)

workflow.set_entry_point("intake")
workflow.add_edge("intake", "extract")
workflow.add_edge("extract", "guideline")
workflow.add_edge("guideline", "decision")
workflow.add_edge("decision", END)

app = workflow.compile()
