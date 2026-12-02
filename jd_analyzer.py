import os
import json
import re
import time
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate

load_dotenv(Path(__file__).resolve().parent / ".env")

_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
_RETRYABLE_STATUS_NAMES = {
    "DEADLINE_EXCEEDED",
    "RESOURCE_EXHAUSTED",
    "UNAVAILABLE",
}


class GeminiUnavailableError(RuntimeError):
    """Raised when Gemini remains temporarily unavailable after retries."""


def _is_retryable_error(error):
    for attribute in ("status_code", "code"):
        status = getattr(error, attribute, None)
        if callable(status):
            status = status()
        if hasattr(status, "value"):
            status = status.value
        try:
            if int(status) in _RETRYABLE_STATUS_CODES:
                return True
        except (TypeError, ValueError):
            pass

    message = str(error).upper()
    return any(
        re.search(rf"\b{status}\b", message)
        for status in _RETRYABLE_STATUS_CODES
    ) or any(status in message for status in _RETRYABLE_STATUS_NAMES)


def _invoke_with_retry(chain, inputs, max_attempts=3):
    for attempt in range(max_attempts):
        try:
            return chain.invoke(inputs)
        except Exception as error:
            if not _is_retryable_error(error):
                raise
            if attempt == max_attempts - 1:
                raise GeminiUnavailableError(
                    "Gemini is temporarily busy or unavailable. "
                    "Please wait a minute and try again."
                ) from error
            time.sleep(2 ** attempt)


def _response_text(response):
    content = response.content
    if isinstance(content, str):
        text = content.strip()
    elif isinstance(content, list):
        text_parts = []
        for part in content:
            if isinstance(part, str):
                text_parts.append(part)
            elif isinstance(part, dict) and isinstance(part.get("text"), str):
                text_parts.append(part["text"])
            elif isinstance(getattr(part, "text", None), str):
                text_parts.append(part.text)
        text = "\n".join(part for part in text_parts if part.strip()).strip()
    else:
        text = ""

    if not text:
        raise ValueError("The AI returned an empty or unsupported response.")
    return text


def get_llm():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing. Add it to the .env file in the project folder."
        )

    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        google_api_key=api_key,
        temperature=0.3,
    )


# ─── PROMPT TEMPLATES ───────────────────────────────────────────────

MATCH_PROMPT = PromptTemplate(
    input_variables=["resume", "job_description"],
    template="""
You are an expert ATS system and senior HR analyst with 10 years of experience.

RESUME:
{resume}

JOB DESCRIPTION:
{job_description}

Analyze the resume against the job description carefully.
Return ONLY a valid JSON object with no extra text, no markdown, no backticks:

{{
  "match_score": <integer 0-100>,
  "ats_score": <integer 0-100>,
  "matched_keywords": ["keyword1", "keyword2"],
  "missing_keywords": ["keyword1", "keyword2"],
  "strengths": ["strength1", "strength2", "strength3"],
  "gaps": ["gap1", "gap2", "gap3"],
  "recommendation": "One sentence overall verdict on this candidate for this role."
}}
"""
)

REWRITE_PROMPT = PromptTemplate(
    input_variables=["resume", "job_description", "missing_keywords"],
    template="""
You are an expert resume writer who specialises in making resumes pass ATS systems.

ORIGINAL RESUME:
{resume}

JOB DESCRIPTION:
{job_description}

MISSING KEYWORDS TO INCORPORATE:
{missing_keywords}

Rewrite the resume bullet points to:
1. Naturally incorporate the missing keywords
2. Use strong action verbs (Built, Developed, Implemented, Designed, Achieved)
3. Add quantified results where possible
4. Match the tone and language of the job description
5. Keep each bullet under 2 lines

Return only the rewritten bullet points as a numbered list.
Do not rewrite the entire resume — only improve the bullet points.
"""
)

INTERVIEW_PROMPT = PromptTemplate(
    input_variables=["resume", "job_description"],
    template="""
You are a senior technical interviewer preparing questions for a candidate.

CANDIDATE RESUME:
{resume}

JOB DESCRIPTION:
{job_description}

Generate exactly 10 interview questions this interviewer would ask this specific candidate.
Mix technical questions (based on their skills) and behavioural questions (based on their experience).

Format as:
TECHNICAL QUESTIONS:
1. ...
2. ...
3. ...
4. ...
5. ...

BEHAVIOURAL QUESTIONS:
6. ...
7. ...
8. ...
9. ...
10. ...
"""
)

COVER_LETTER_PROMPT = PromptTemplate(
    input_variables=["resume", "job_description", "company_name"],
    template="""
You are an expert career coach writing a cover letter for a candidate.

CANDIDATE RESUME:
{resume}

JOB DESCRIPTION:
{job_description}

COMPANY NAME:
{company_name}

Write a professional, concise cover letter (3 paragraphs max) that:
1. Opens with a strong hook mentioning the specific role
2. Highlights 2-3 most relevant experiences from the resume
3. Shows genuine interest in the company
4. Ends with a confident call to action

Keep it under 250 words. Professional but not robotic.
"""
)


# ─── ANALYSIS FUNCTIONS ─────────────────────────────────────────────

def analyze_resume(resume_text, jd_text):
    """
    Core function — runs match analysis and returns structured JSON result.
    Uses Gemini to compare resume against JD and extract insights.
    """
    chain = MATCH_PROMPT | get_llm()
    response = _invoke_with_retry(chain, {
        "resume": resume_text,
        "job_description": jd_text
    })
    clean = _response_text(response)

    if clean.startswith("```"):
        clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", clean, flags=re.IGNORECASE)

    json_start = clean.find("{")
    if json_start == -1:
        raise ValueError("The AI returned a response without a JSON analysis.")

    try:
        result, _ = json.JSONDecoder().raw_decode(clean[json_start:])
    except json.JSONDecodeError as error:
        raise ValueError("The AI returned an invalid JSON analysis. Please try again.") from error

    if not isinstance(result, dict):
        raise ValueError("The AI returned an invalid analysis format. Please try again.")

    for score_name in ("match_score", "ats_score"):
        score = result.get(score_name)
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 100:
            raise ValueError(f"The AI returned an invalid {score_name.replace('_', ' ')}.")

    for list_name in ("matched_keywords", "missing_keywords", "strengths", "gaps"):
        values = result.get(list_name)
        if not isinstance(values, list) or not all(
            isinstance(value, str) for value in values
        ):
            raise ValueError(f"The AI returned invalid {list_name.replace('_', ' ')}.")

    if not isinstance(result.get("recommendation"), str):
        raise ValueError("The AI returned an invalid recommendation.")

    return result


def rewrite_resume_bullets(resume_text, jd_text, missing_keywords):
    """
    Takes missing keywords and rewrites resume bullets to incorporate them.
    This is the unique feature that LinkedIn and Naukri don't offer.
    """
    chain = REWRITE_PROMPT | get_llm()
    response = _invoke_with_retry(chain, {
        "resume": resume_text,
        "job_description": jd_text,
        "missing_keywords": ", ".join(missing_keywords)
    })
    return _response_text(response)


def generate_interview_questions(resume_text, jd_text):
    """
    Generates 10 personalised interview questions based on resume and JD.
    Mix of technical and behavioural questions.
    """
    chain = INTERVIEW_PROMPT | get_llm()
    response = _invoke_with_retry(chain, {
        "resume": resume_text,
        "job_description": jd_text
    })
    return _response_text(response)


def generate_cover_letter(resume_text, jd_text, company_name):
    """
    Generates a tailored cover letter based on resume and JD.
    Bonus feature — makes the tool even more useful.
    """
    chain = COVER_LETTER_PROMPT | get_llm()
    response = _invoke_with_retry(chain, {
        "resume": resume_text,
        "job_description": jd_text,
        "company_name": company_name
    })
    return _response_text(response)
