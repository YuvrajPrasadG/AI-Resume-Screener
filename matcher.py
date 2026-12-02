from functools import lru_cache

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS


def chunk_text(text):
    """
    Splits resume text into overlapping chunks for RAG pipeline.
    chunk_size=500 keeps each chunk small enough to be meaningful.
    chunk_overlap=50 ensures context is not lost between chunks.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", " ", ""]
    )
    return splitter.split_text(text)


@lru_cache(maxsize=1)
def _get_embeddings():
    return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")


def build_vector_store(chunks):
    """
    Converts text chunks into vector embeddings and stores in FAISS.
    Uses HuggingFace all-MiniLM-L6-v2 — free, fast, no API key needed.
    """
    if not chunks:
        raise ValueError("Cannot build a resume search index from empty text.")
    return FAISS.from_texts(chunks, _get_embeddings())


def retrieve_relevant_sections(vector_store, query, k=3):
    """
    Retrieves top k most relevant resume sections for a given query.
    This is the core of RAG — only relevant context sent to LLM.
    """
    if not query.strip() or k <= 0 or vector_store.index.ntotal == 0:
        return ""
    results = vector_store.similarity_search(
        query,
        k=min(k, vector_store.index.ntotal),
    )
    return "\n".join([r.page_content for r in results])


def build_resume_rag(resume_text):
    """
    Full RAG pipeline — takes raw resume text and returns vector store.
    Call this once per session when resume is uploaded.
    """
    chunks = chunk_text(resume_text.strip())
    vector_store = build_vector_store(chunks)
    return vector_store
