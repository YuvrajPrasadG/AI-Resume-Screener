import PyPDF2


def extract_text_from_pdf(pdf_file):
    """
    Extracts all text from an uploaded PDF file.
    Works with Streamlit file uploader output directly.
    """
    reader = PyPDF2.PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        extracted = page.extract_text()
        if extracted:
            text += extracted + "\n"
    return text.strip()
