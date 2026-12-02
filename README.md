# AI Resume Screener

An AI-powered resume analysis tool built with LangChain, RAG, Google Gemini, and Streamlit.
Upload your resume and paste any job description to get instant, actionable insights.

## Live Demo

No hosted demo is currently configured. Follow the local setup instructions below
to run the app.

---

## Features

| Feature | Description |
|---------|-------------|
| Match Score | AI scores how well your resume matches the JD (0-100%) |
| ATS Score | Predicts how well you pass Applicant Tracking Systems |
| Keyword Analysis | Shows exactly which keywords matched and which are missing |
| Resume Rewriter | AI rewrites your bullets to incorporate missing keywords |
| Interview Prep | Generates 10 personalised interview questions for the role |
| Cover Letter | Writes a tailored cover letter for the specific company |
| RAG Search | Search your own resume using natural language queries |

---

## Tech Stack

- **Python** — Core language
- **LangChain** — LLM orchestration and prompt engineering
- **Google Gemini 2.5 Flash** — LLM for analysis and generation
- **RAG (Retrieval Augmented Generation)** — Intelligent context retrieval
- **FAISS** — Vector database for resume embedding storage
- **HuggingFace Sentence Transformers** — Text embeddings (all-MiniLM-L6-v2)
- **Streamlit** — Interactive web UI
- **PyPDF2** — PDF text extraction

---

## How to Run Locally

### 1. Clone the repository
```bash
git clone https://github.com/yuvrajprasadg/ai-resume-screener.git
cd ai-resume-screener
```

### 2. Create a virtual environment
Use Python 3.10 or newer. On Windows, Python 3.12 or 3.13 is recommended.

```bash
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies
```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Set up your API key
- Get a free Gemini API key from [aistudio.google.com](https://aistudio.google.com)
- Create a `.env` file in the project root:
```
GEMINI_API_KEY=your_key_here
```

### 5. Run the app
```bash
python -m streamlit run main.py
```
The app opens at `http://localhost:8501`

If you opened the parent folder in VS Code, first change to the project folder:
```powershell
cd .\ai-resume-screener
```

The first resume analysis downloads the embedding model and may take a few
minutes. Set `GEMINI_MODEL` in `.env` to override the default
`gemini-3.5-flash-lite` model. If you have previously set `GEMINI_MODEL` to an
unavailable model, update or remove that setting.

Temporary Gemini overload and rate-limit errors are retried automatically up
to three times. If Gemini remains unavailable, wait briefly and submit the
analysis again.

---

## Project Structure

```
ai-resume-screener/
  main.py            — Streamlit UI and app logic
  resume_parser.py   — PDF text extraction
  matcher.py         — RAG pipeline with FAISS vector store
  jd_analyzer.py     — LLM analysis functions with LangChain
  requirements.txt   — All dependencies
  .env               — API key (never upload this to GitHub)
  .gitignore         — Files excluded from Git
```

---

## How It Works

1. **Resume uploaded** → PyPDF2 extracts all text
2. **RAG pipeline** → Text split into chunks → HuggingFace embeddings → FAISS vector store
3. **LLM Analysis** → LangChain PromptTemplates send resume + JD to Gemini
4. **Structured output** → Gemini returns JSON with scores, keywords, strengths, gaps
5. **Streamlit UI** → Results displayed across 5 interactive tabs

---

## Built By

**Yuvraj Prasad G**
MCA Graduate | AI/ML Engineer | Bengaluru, India
- LinkedIn: [linkedin.com/in/yuvraj-prasad-g](https://linkedin.com/in/yuvraj-prasad-g)
- GitHub: [github.com/yuvrajprasadg](https://github.com/yuvrajprasadg)
