import streamlit as st
import json
import os
import io
from docx import Document

from pa_prior_auth_poc.src.graph.workflow import app
from pa_prior_auth_poc.src.batch_runner import run_batch_for_folder


st.set_page_config(page_title="Prior Auth Dashboard", layout="wide")

st.title("🩺 Prior Authorization Decision Dashboard")

st.sidebar.header("Input Options")

mode = st.sidebar.radio(
    "Choose Mode",
    ["Single Request", "Batch Mode (Select Folder)"]
)

st.sidebar.markdown("### Provider Letter Language")
letter_language = st.sidebar.selectbox(
    "Select language for provider letter",
    ["English", "Spanish", "French"],
    index=0
)

st.sidebar.markdown("### Member Letter Language")
member_letter_language = st.sidebar.selectbox(
    "Select language for member letter",
    ["English", "Spanish", "French"],
    index=0
)


def render_case(result):
    st.markdown("### 👤 Member Details")
    member = result.get("structured_request", {}).get("member", {})
    st.write(f"- ID: {member.get('id', '—')}")
    st.write(f"- Age: {member.get('age', '—')}")

    st.markdown("### 🧬 Diagnosis")
    diagnosis = result.get("structured_request", {}).get("request", {}).get("diagnosis", None)
    st.write(diagnosis if diagnosis else "None")

    st.markdown("### 📝 Clinical Notes")
    notes = result.get("structured_request", {}).get("request", {}).get("notes", "")
    st.write(notes)

    st.markdown("### 🧼 Normalized Clinical Note")
    st.write(result.get("normalized_note", "—"))

    st.markdown("### 🔍 Clinical Facts")
    facts = result.get("clinical_facts", {})
    st.write(f"- Pain Duration (weeks): {facts.get('pain_duration_weeks', '—')}")
    st.write(f"- Conservative Therapy: {'Yes' if facts.get('conservative_therapy') else 'No'}")
    st.write(f"- Radicular Symptoms: {'Yes' if facts.get('radicular_symptoms') else 'No'}")
    st.write(f"- Prior MRI in last 6 months: {'Yes' if facts.get('prior_mri_6mo') else 'No'}")

    st.markdown("### 📘 Guideline Evaluation")
    guideline = result.get("guideline_eval", {})
    criteria = guideline.get("criteria_results", {})
    st.write(f"- Pain Duration OK: {'✔' if criteria.get('pain_duration_ok') else '❌'}")
    st.write(f"- Conservative Therapy OK: {'✔' if criteria.get('conservative_therapy_ok') else '❌'}")
    st.write(f"- Radicular Symptoms OK: {'✔' if criteria.get('radicular_ok') else '❌'}")
    st.write(f"- No Recent MRI: {'✔' if criteria.get('no_recent_mri') else '❌'}")
    st.write(f"- **Meets All Criteria:** {'✔' if guideline.get('meets_all') else '❌'}")

    st.markdown("### 🛑 Final Decision")
    decision = result.get("decision", {})
    st.write(decision.get("status", "—"))

    st.markdown("### 🧾 Rationale (Explanation)")
    st.write(decision.get("rationale", "—"))

    st.markdown("### 💡 Recommendation for Approval")
    st.write(result.get("recommendation", "—"))

    st.markdown("### 🧑‍⚕️ Reviewer Summary")
    st.write(result.get("summary", "—"))

    st.markdown("### 📄 Appeal Letter Draft")
    appeal = result.get("appeal_letter", "")
    if appeal:
        st.text_area("Appeal Letter", value=appeal, height=200)
    else:
        st.write("No appeal letter generated (case approved).")

    # -----------------------------
    # PROVIDER LETTER + DOWNLOADS
    # -----------------------------
    st.markdown("### 📠 Provider Letter (Auto-Generated)")
    provider_letter = result.get("provider_letter", "")

    if provider_letter:
        st.text_area("Provider Letter", value=provider_letter, height=220)

        st.markdown("### 📎 Download Provider Letter")

        # TXT download
        st.download_button(
            label="Download Provider Letter as .txt",
            data=provider_letter,
            file_name="provider_letter.txt",
            mime="text/plain"
        )

        # DOCX download
        doc = Document()
        for line in provider_letter.split("\n"):
            doc.add_paragraph(line)

        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)

        st.download_button(
            label="Download Provider Letter as .docx",
            data=buffer,
            file_name="provider_letter.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
    else:
        st.write("No provider letter available.")

    # -----------------------------
    # MEMBER LETTER + DOWNLOADS
    # -----------------------------
    st.markdown("### 🧾 Member Letter (Auto-Generated)")
    member_letter = result.get("member_letter", "")

    if member_letter:
        st.text_area("Member Letter", value=member_letter, height=220)

        st.markdown("### 📎 Download Member Letter")

        # TXT download
        st.download_button(
            label="Download Member Letter as .txt",
            data=member_letter,
            file_name="member_letter.txt",
            mime="text/plain"
        )

        # DOCX download
        doc_m = Document()
        for line in member_letter.split("\n"):
            doc_m.add_paragraph(line)

        buffer_m = io.BytesIO()
        doc_m.save(buffer_m)
        buffer_m.seek(0)

        st.download_button(
            label="Download Member Letter as .docx",
            data=buffer_m,
            file_name="member_letter.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
    else:
        st.write("No member letter available.")

    st.markdown("### 📊 Confidence Scores")
    conf = result.get("confidence", {})
    st.write(f"- Extraction: {conf.get('extraction', '—')}")
    st.write(f"- Guideline: {conf.get('guideline', '—')}")
    st.write(f"- Decision: {conf.get('decision', '—')}")

    st.markdown("### 🤖 Raw LLM Extraction")
    raw_extraction = result.get("raw_extraction", "")
    try:
        parsed = json.loads(raw_extraction)
        for k, v in parsed.items():
            st.write(f"- {k}: {v}")
    except Exception:
        if raw_extraction:
            st.code(raw_extraction)
        else:
            st.write("No raw extraction available.")


# -----------------------------
# SINGLE REQUEST MODE
# -----------------------------
if mode == "Single Request":
    st.subheader("Single Request Processing")

    st.markdown("### 📄 Upload a PDF (optional)")
    uploaded_pdf = st.file_uploader("Upload PDF file", type=["pdf"])

    pdf_text = None
    if uploaded_pdf is not None:
        import pdfplumber
        with pdfplumber.open(uploaded_pdf) as pdf:
            pages = [page.extract_text() for page in pdf.pages]
            pdf_text = "\n".join(pages)

        st.success("PDF uploaded and text extracted successfully!")
        st.markdown("#### Extracted PDF Text Preview")
        st.text_area("PDF Text", pdf_text, height=200)

    st.markdown("### ✏️ Or paste text / JSON / EDI 278")
    input_text = st.text_area(
        "Paste Portal JSON, EDI 278, or raw clinical text",
        height=250
    )

    if st.button("Run Decision"):
        if uploaded_pdf is not None:
            raw = pdf_text
            source_type = "pdf_clinical_note"

        elif input_text.strip():
            try:
                raw = json.loads(input_text)
                source_type = "portal_json"
            except Exception:
                raw = input_text
                source_type = "raw_text"

        else:
            st.error("Please upload a PDF or paste text.")
            st.stop()

        result = app.invoke(
            {
                "raw_request": raw,
                "source_type": source_type,
                "letter_language": letter_language,
                "member_letter_language": member_letter_language,
            },
            config={},
        )

        st.markdown("## 🧾 Result")
        render_case(result)


# -----------------------------
# BATCH MODE (SELECT FOLDER + FILE)
# -----------------------------
else:
    st.subheader("Batch Processing from mock_data Folder")

    mock_root = "pa_prior_auth_poc/mock_data"
    folders = [d for d in os.listdir(mock_root) if os.path.isdir(os.path.join(mock_root, d))]

    selected_folder = st.selectbox("Choose a folder to run:", folders)

    if selected_folder:
        folder_path = os.path.join(mock_root, selected_folder)
        files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]

        run_mode = st.radio(
            "Choose how to run:",
            ["Run ALL files in this folder", "Run a specific file"]
        )

        if run_mode == "Run a specific file":
            selected_file = st.selectbox("Choose a file:", files)
        else:
            selected_file = None

        if st.button("Run"):
            if run_mode == "Run ALL files in this folder":
                # If you want batch to also respect languages, update run_batch_for_folder accordingly
                results = run_batch_for_folder(selected_folder)
                st.success(f"Processed {len(results)} files from {selected_folder}")

                for r in results:
                    st.markdown("---")
                    st.markdown(f"## 📄 File: **{r['file']}**")
                    st.write(f"**Type:** {r['type']}")
                    render_case(r)

            else:
                file_path = os.path.join(folder_path, selected_file)

                from pa_prior_auth_poc.src.batch_runner import detect_type, load_file

                req_type = detect_type(selected_file)
                raw = load_file(file_path)

                result = app.invoke(
                    {
                        "raw_request": raw,
                        "source_type": req_type,
                        "letter_language": letter_language,
                        "member_letter_language": member_letter_language,
                    },
                    config={},
                )

                st.success(f"Processed file: {selected_file}")

                st.markdown("---")
                st.markdown(f"## 📄 File: **{selected_file}**")
                st.write(f"**Type:** {req_type}")
                render_case(result)
