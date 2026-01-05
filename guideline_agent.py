def guideline_agent(state):
    facts = state.get("clinical_facts", {})

    # Compute guideline criteria
    criteria = {
        "pain_duration_ok": facts.get("pain_duration_weeks", 0) >= 6,
        "conservative_therapy_ok": facts.get("conservative_therapy", False),
        "radicular_ok": facts.get("radicular_symptoms", False),
        "no_recent_mri": not facts.get("prior_mri_6mo", False)
    }

    # Store results for downstream decision agent
    state["guideline_eval"] = {
        "criteria_results": criteria,
        "meets_all": all(criteria.values())
    }

    return state
