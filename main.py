import hashlib
import html
from io import BytesIO

import streamlit as st

from jd_analyzer import (
    analyze_resume,
    generate_cover_letter,
    generate_interview_questions,
    rewrite_resume_bullets,
)
from matcher import build_resume_rag, retrieve_relevant_sections
from resume_parser import extract_text_from_pdf


st.set_page_config(
    page_title="AI Resume Screener",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@700;800&display=swap');

    .stApp {
        background:
            radial-gradient(circle at 12% 8%, rgba(255, 255, 255, 0.95) 0, rgba(255, 255, 255, 0) 24rem),
            radial-gradient(circle at 90% 18%, rgba(125, 211, 252, 0.38) 0, rgba(125, 211, 252, 0) 28rem),
            linear-gradient(145deg, #edf8ff 0%, #d8f0fb 48%, #b9ddef 100%);
        color: #18324a;
        font-family: "DM Sans", sans-serif;
    }

    [data-testid="stHeader"] {
        background: rgba(255, 255, 255, 0.18);
        backdrop-filter: blur(12px);
    }

    .block-container {
        max-width: 1180px;
        padding-top: 2.2rem;
        padding-bottom: 3rem;
    }

    .main-title {
        font-family: "Manrope", sans-serif;
        font-size: 3rem;
        font-weight: 800;
        letter-spacing: -0.04em;
        color: #163b63;
        text-align: center;
        margin: 0.4rem 0 0.35rem;
        text-shadow: 0 2px 18px rgba(255, 255, 255, 0.75);
    }

    .sub-title {
        max-width: 760px;
        margin: 0 auto 1.8rem;
        color: #55758d;
        font-size: 1.02rem;
        line-height: 1.65;
        text-align: center;
    }

    [data-testid="stHorizontalBlock"] {
        gap: 1.25rem;
    }

    [data-testid="stColumn"] {
        background: rgba(255, 255, 255, 0.72);
        border: 1px solid rgba(255, 255, 255, 0.88);
        border-radius: 18px;
        padding: 1.15rem 1.25rem;
        box-shadow: 0 12px 34px rgba(41, 96, 134, 0.10);
        backdrop-filter: blur(14px);
    }

    [data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.78);
        border: 1px solid rgba(255, 255, 255, 0.92);
        border-radius: 16px;
        padding: 1rem;
        box-shadow: 0 10px 28px rgba(41, 96, 134, 0.08);
    }

    [data-testid="stMetricLabel"] {
        color: #55758d;
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: #174f78;
        font-family: "Manrope", sans-serif;
    }

    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea {
        border: 1px solid #b8d9ea;
        border-radius: 12px;
        background: rgba(255, 255, 255, 0.82);
        color: #18324a;
    }

    [data-baseweb="tab-list"] {
        background: rgba(255, 255, 255, 0.55);
        border: 1px solid rgba(255, 255, 255, 0.82);
        border-radius: 14px;
        padding: 0.35rem;
        box-shadow: 0 8px 24px rgba(41, 96, 134, 0.07);
    }

    [data-baseweb="tab"] {
        border-radius: 10px;
        color: #55758d;
        font-weight: 600;
    }

    [aria-selected="true"][data-baseweb="tab"] {
        background: #ffffff;
        color: #1d70a1;
        box-shadow: 0 4px 14px rgba(41, 96, 134, 0.10);
    }

    .matched-keyword {
        background: #dcfce7;
        color: #166534;
        padding: 4px 10px;
        border-radius: 20px;
        margin: 3px;
        display: inline-block;
        font-size: 0.85rem;
    }
    .missing-keyword {
        background: #fee2e2;
        color: #991b1b;
        padding: 4px 10px;
        border-radius: 20px;
        margin: 3px;
        display: inline-block;
        font-size: 0.85rem;
    }
    .stButton > button {
        background: linear-gradient(135deg, #2587c2, #1e67a2);
        color: white;
        border: none;
        border-radius: 11px;
        padding: 0.72rem 2rem;
        font-size: 1rem;
        font-weight: 700;
        width: 100%;
        box-shadow: 0 8px 18px rgba(30, 103, 162, 0.22);
        transition: transform 160ms ease, box-shadow 160ms ease;
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #2e96d1, #235d94);
        transform: translateY(-1px);
        box-shadow: 0 12px 24px rgba(30, 103, 162, 0.28);
    }
</style>
""",
    unsafe_allow_html=True,
)

st.markdown('<p class="main-title">AI Resume Screener</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="sub-title">Upload your resume and paste a job description — '
    "get instant AI-powered match analysis, keyword gaps, "
    "interview prep, and resume rewriting.</p>",
    unsafe_allow_html=True,
)
st.divider()

col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.subheader("Upload Resume")
    uploaded_file = st.file_uploader(
        "Upload your resume as a PDF",
        type=["pdf"],
        help="Make sure your resume is in PDF format",
        key="resume_upload",
    )
    if uploaded_file:
        st.success(f"Uploaded: {uploaded_file.name}")

with col2:
    st.subheader("Paste Job Description")
    jd_text = st.text_area(
        "Paste the full job description here",
        height=200,
        placeholder="Paste the job description from LinkedIn, Naukri, or any job portal...",
        key="job_description",
    )
    company_name = st.text_input(
        "Company Name (for cover letter)",
        placeholder="e.g. Accenture, Google, BEL...",
        key="company_name",
    )

st.divider()

col_btn = st.columns([1, 2, 1])[1]
with col_btn:
    analyse_clicked = st.button("Analyse My Resume", key="analyse_resume")

if analyse_clicked:
    if not uploaded_file:
        st.error("Please upload your resume PDF first.")
    elif not jd_text.strip():
        st.error("Please paste the job description first.")
    else:
        resume_bytes = uploaded_file.getvalue()
        input_fingerprint = hashlib.sha256(
            resume_bytes + jd_text.encode("utf-8")
        ).hexdigest()

        try:
            with st.spinner("Reading your resume..."):
                resume_text = extract_text_from_pdf(BytesIO(resume_bytes))

            if not resume_text:
                st.error(
                    "Could not extract text from this PDF. "
                    "Make sure it contains selectable text and is not scanned."
                )
            else:
                with st.spinner("Building knowledge base from your resume..."):
                    vector_store = build_resume_rag(resume_text)

                with st.spinner("Analysing match against job description..."):
                    result = analyze_resume(resume_text, jd_text)

                st.session_state["analysis"] = {
                    "fingerprint": input_fingerprint,
                    "resume_text": resume_text,
                    "vector_store": vector_store,
                    "result": result,
                }
                st.session_state.pop("generated_content", None)
                st.success("Analysis complete!")
        except Exception as error:
            st.error(f"Could not analyse this resume: {error}")

resume_bytes = uploaded_file.getvalue() if uploaded_file else b""
current_fingerprint = hashlib.sha256(
    resume_bytes + jd_text.encode("utf-8")
).hexdigest()
analysis = st.session_state.get("analysis")

if analysis and analysis["fingerprint"] != current_fingerprint:
    st.info("Your resume or job description has changed. Analyse again to refresh results.")
    analysis = None

if analysis:
    result = analysis["result"]
    resume_text = analysis["resume_text"]
    vector_store = analysis["vector_store"]
    generated_content = st.session_state.setdefault("generated_content", {})

    st.divider()
    st.subheader("Overall Scores")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Match Score", f"{result.get('match_score', 0)}%")
    with c2:
        st.metric("ATS Score", f"{result.get('ats_score', 0)}%")
    with c3:
        st.metric("Keywords Matched", len(result.get("matched_keywords", [])))
    with c4:
        st.metric("Keywords Missing", len(result.get("missing_keywords", [])))

    st.divider()
    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "Match Analysis",
            "Resume Rewriter",
            "Interview Prep",
            "Cover Letter",
            "RAG Search",
        ]
    )

    with tab1:
        st.subheader("Match Analysis")
        recommendation = result.get("recommendation", "")
        if recommendation:
            st.info(f"AI Verdict: {recommendation}")

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**Matched Keywords**")
            matched_keywords = result.get("matched_keywords", [])
            if matched_keywords:
                keyword_html = "".join(
                    '<span class="matched-keyword">✓ '
                    f"{html.escape(str(keyword))}</span>"
                    for keyword in matched_keywords
                )
                st.markdown(keyword_html, unsafe_allow_html=True)
            else:
                st.write("No matches found.")

        with col_b:
            st.markdown("**Missing Keywords**")
            missing_keywords = result.get("missing_keywords", [])
            if missing_keywords:
                keyword_html = "".join(
                    '<span class="missing-keyword">✗ '
                    f"{html.escape(str(keyword))}</span>"
                    for keyword in missing_keywords
                )
                st.markdown(keyword_html, unsafe_allow_html=True)
            else:
                st.write("No major gaps found.")

        st.divider()
        col_s, col_g = st.columns(2)
        with col_s:
            st.markdown("**Your Strengths for this Role**")
            for index, strength in enumerate(result.get("strengths", []), 1):
                st.success(f"{index}. {strength}")
        with col_g:
            st.markdown("**Gaps to Address**")
            for index, gap in enumerate(result.get("gaps", []), 1):
                st.error(f"{index}. {gap}")

    with tab2:
        st.subheader("AI Resume Rewriter")
        st.caption(
            "The AI rewrites your resume bullets to naturally incorporate "
            "missing keywords and match the job description."
        )
        if st.button("Rewrite My Resume Bullets", key="rewrite_resume"):
            try:
                with st.spinner("Rewriting your resume bullets..."):
                    generated_content["rewritten_bullets"] = rewrite_resume_bullets(
                        resume_text,
                        jd_text,
                        result.get("missing_keywords", []),
                    )
            except Exception as error:
                st.error(f"Could not rewrite resume bullets: {error}")
        rewritten = generated_content.get("rewritten_bullets")
        if rewritten:
            st.markdown("**Rewritten Bullet Points:**")
            st.write(rewritten)
            st.download_button(
                "Download Rewritten Bullets",
                rewritten,
                file_name="rewritten_bullets.txt",
                key="download_rewritten_bullets",
            )

    with tab3:
        st.subheader("Interview Question Generator")
        st.caption(
            "10 personalised interview questions based on your resume "
            "and this specific job description."
        )
        if st.button("Generate Interview Questions", key="generate_questions"):
            try:
                with st.spinner("Generating interview questions..."):
                    generated_content["interview_questions"] = (
                        generate_interview_questions(resume_text, jd_text)
                    )
            except Exception as error:
                st.error(f"Could not generate interview questions: {error}")
        questions = generated_content.get("interview_questions")
        if questions:
            st.write(questions)
            st.download_button(
                "Download Questions",
                questions,
                file_name="interview_questions.txt",
                key="download_interview_questions",
            )

    with tab4:
        st.subheader("Cover Letter Generator")
        st.caption(
            "A tailored cover letter based on your resume and the job description."
        )
        if not company_name.strip():
            st.warning(
                "Enter the company name above to generate a personalised cover letter."
            )
        elif st.button("Generate Cover Letter", key="generate_cover_letter"):
            try:
                with st.spinner("Writing your cover letter..."):
                    generated_content["cover_letter"] = {
                        "company": company_name.strip(),
                        "text": generate_cover_letter(
                            resume_text, jd_text, company_name.strip()
                        ),
                    }
            except Exception as error:
                st.error(f"Could not generate the cover letter: {error}")

        cover_letter = generated_content.get("cover_letter")
        if cover_letter and cover_letter["company"] == company_name.strip():
            st.write(cover_letter["text"])
            st.download_button(
                "Download Cover Letter",
                cover_letter["text"],
                file_name="cover_letter.txt",
                key="download_cover_letter",
            )

    with tab5:
        st.subheader("Search Your Resume")
        st.caption(
            "Ask anything about your resume — powered by retrieval augmented generation."
        )
        query = st.text_input(
            "Ask a question about your resume",
            placeholder="e.g. What Python experience do I have?",
            key="resume_search_query",
        )
        if query.strip():
            try:
                with st.spinner("Searching your resume..."):
                    relevant_sections = retrieve_relevant_sections(
                        vector_store, query.strip()
                    )
                st.markdown("**Most Relevant Sections Found:**")
                if relevant_sections:
                    st.text_area("Results", relevant_sections, height=200)
                else:
                    st.info("No relevant sections were found.")
            except Exception as error:
                st.error(f"Could not search your resume: {error}")
else:
    st.markdown(
        """
### How to use this tool

1. **Upload your resume** as a PDF on the left
2. **Paste the job description** from any job portal on the right
3. **Enter the company name** if you want a cover letter
4. **Click Analyse** and explore the results across five tabs

| Tab | What you get |
|-----|-------------|
| Match Analysis | Score, matched keywords, missing keywords, strengths, gaps |
| Resume Rewriter | AI rewrites your bullets to match the job description |
| Interview Prep | 10 personalised questions for this role |
| Cover Letter | Tailored cover letter for the company |
| RAG Search | Search your resume using natural language |

---
**Built with:** Python · LangChain · Google Gemini · RAG · FAISS · Streamlit
"""
    )
