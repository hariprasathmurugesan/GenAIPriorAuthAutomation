from textwrap import dedent
from pa_prior_auth_poc.src.agents.llm_factory import get_llm

llm = get_llm()


SUMMARY_PROMPT = """
You are a clinical reviewer summarizing a prior authorization case.

Summarize the case in 2-4 sentences using:
- Member info (if available)
- Key clinical facts
- Guideline outcome
- Final decision

Be concise, neutral, and clear.

Case data:
Structured request: {structured_request}
Clinical facts: {clinical_facts}
Guideline evaluation: {guideline_eval}
Decision: {decision_status}
"""


RECOMMENDATION_PROMPT = """
You are a utilization management assistant.

Given the clinical facts and guideline evaluation, explain what would be needed
for this request to meet criteria for approval.

Return 2-4 concise bullet points, focusing on:
- Missing conservative therapy
- Insufficient duration
- Lack of radicular symptoms
- Recent MRI

Case data:
Clinical facts: {clinical_facts}
Guideline evaluation: {guideline_eval}
"""


APPEAL_LETTER_PROMPT = """
You are drafting a professional appeal letter for a denied prior authorization request.

Write a short letter (2-4 paragraphs) that:
- Explains why the request was denied
- References the key clinical facts
- Suggests what additional information or treatment might support approval
- Uses professional, neutral language.

Case data:
Structured request: {structured_request}
Clinical facts: {clinical_facts}
Guideline evaluation: {guideline_eval}
Decision rationale: {rationale}
"""


PROVIDER_LETTER_PROMPT = """
You are generating a provider-facing utilization management letter for a prior authorization decision.

Write a clear, concise letter addressed to the requesting provider that:
- States whether the request is approved or denied
- References the member and procedure
- Summarizes the key clinical factors
- If denied, lists the unmet criteria and what is needed for approval
- Uses professional, neutral language
- Is suitable for fax or portal communication.

The letter MUST be written in the following language: {language}

Do NOT translate or alter clinical meaning or guideline logic. Only translate the wording and tone.

Return the letter as plain text, no extra commentary.

Case data:
Decision status: {decision_status}
Structured request: {structured_request}
Clinical facts: {clinical_facts}
Guideline evaluation: {guideline_eval}
Decision rationale: {rationale}
Recommendation for approval: {recommendation}
"""


MEMBER_LETTER_PROMPT = """
You are generating a member-facing letter for a prior authorization decision.

Write a clear, simple letter addressed to the member that:
- States whether the request is approved or denied
- Explains the decision in non-clinical, easy-to-understand language
- If denied, explains the main reason(s) in plain language
- Explains what the member can do next (send more info, appeal, contact us)
- Uses a respectful, supportive tone
- Is suitable for mailing or portal communication.

The letter MUST be written in the following language: {language}

Do NOT change the underlying decision or clinical meaning. Only adjust the wording and tone for the member.

Return the letter as plain text, no extra commentary.

Case data:
Decision status: {decision_status}
Structured request: {structured_request}
Clinical facts: {clinical_facts}
Guideline evaluation: {guideline_eval}
Decision rationale: {rationale}
Recommendation for approval: {recommendation}
"""


def decision_agent(state):
    guideline = state.get("guideline_eval", {})
    facts = state.get("clinical_facts", {})
    structured = state.get("structured_request", {})

    provider_language = state.get("letter_language", "English")
    member_language = state.get("member_letter_language", "English")

    criteria = guideline.get("criteria_results", {})
    meets_all = guideline.get("meets_all", False)

    failed_reasons = []

    if not criteria.get("pain_duration_ok", False):
        failed_reasons.append(
            f"- Pain duration is too short (only {facts.get('pain_duration_weeks')} weeks)"
        )

    if not criteria.get("conservative_therapy_ok", False):
        failed_reasons.append(
            "- Conservative therapy not completed (e.g., PT, NSAIDs)"
        )

    if not criteria.get("radicular_ok", False):
        failed_reasons.append(
            "- No radicular symptoms documented"
        )

    if not criteria.get("no_recent_mri", False):
        failed_reasons.append(
            "- MRI was already performed within the last 6 months"
        )

    if meets_all:
        explanation = (
            "This request is approved because all guideline criteria were met, "
            "including adequate pain duration, completion of conservative therapy, "
            "presence of radicular symptoms, and no recent MRI."
        )
        status = "APPROVE"
    else:
        explanation = (
            "This request is denied because the following criteria were not met:\n"
            + "\n".join(failed_reasons)
        )
        status = "DENY"

    # Confidence scoring
    extraction_conf = 1.0
    if facts.get("pain_duration_weeks", 0) == 0:
        extraction_conf -= 0.2
    if facts.get("conservative_therapy") is None:
        extraction_conf -= 0.2

    guideline_conf = 1.0
    decision_conf = min(extraction_conf, guideline_conf)

    confidence = {
        "extraction": round(max(extraction_conf, 0.0), 2),
        "guideline": round(guideline_conf, 2),
        "decision": round(decision_conf, 2),
    }

    # LLM: Reviewer summary
    summary_prompt = dedent(SUMMARY_PROMPT).format(
        structured_request=structured,
        clinical_facts=facts,
        guideline_eval=guideline,
        decision_status=status,
    )
    summary_resp = llm.invoke(summary_prompt)
    summary = summary_resp.content if hasattr(summary_resp, "content") else str(summary_resp)

    # LLM: Recommendation
    recommendation_prompt = dedent(RECOMMENDATION_PROMPT).format(
        clinical_facts=facts,
        guideline_eval=guideline,
    )
    rec_resp = llm.invoke(recommendation_prompt)
    recommendation = rec_resp.content if hasattr(rec_resp, "content") else str(rec_resp)

    # LLM: Appeal letter (DENY only)
    appeal_letter = ""
    if status == "DENY":
        appeal_prompt = dedent(APPEAL_LETTER_PROMPT).format(
            structured_request=structured,
            clinical_facts=facts,
            guideline_eval=guideline,
            rationale=explanation,
        )
        appeal_resp = llm.invoke(appeal_prompt)
        appeal_letter = appeal_resp.content if hasattr(appeal_resp, "content") else str(appeal_resp)

    # LLM: Provider letter (multi-language)
    provider_letter_prompt = dedent(PROVIDER_LETTER_PROMPT).format(
        decision_status=status,
        structured_request=structured,
        clinical_facts=facts,
        guideline_eval=guideline,
        rationale=explanation,
        recommendation=recommendation,
        language=provider_language,
    )
    provider_resp = llm.invoke(provider_letter_prompt)
    provider_letter = provider_resp.content if hasattr(provider_resp, "content") else str(provider_resp)

    # LLM: Member letter (multi-language)
    member_letter_prompt = dedent(MEMBER_LETTER_PROMPT).format(
        decision_status=status,
        structured_request=structured,
        clinical_facts=facts,
        guideline_eval=guideline,
        rationale=explanation,
        recommendation=recommendation,
        language=member_language,
    )
    member_resp = llm.invoke(member_letter_prompt)
    member_letter = member_resp.content if hasattr(member_resp, "content") else str(member_resp)

    state["decision"] = {
        "status": status,
        "rationale": explanation,
        "failed_criteria": failed_reasons,
        "guideline_eval": guideline,
    }

    state["summary"] = summary
    state["recommendation"] = recommendation
    state["appeal_letter"] = appeal_letter
    state["confidence"] = confidence
    state["provider_letter"] = provider_letter
    state["member_letter"] = member_letter
    state["letter_language"] = provider_language
    state["member_letter_language"] = member_language

    return state
