import io

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

def extract_text(file_bytes: bytes, filename: str) -> str:
    """ Return the plain text inside an uploaded file. """
    name = filename.lower()
    if name.endswith(".pdf"):
        return _extract_pdf(file_bytes)
    if name.endswith((".txt", ".md")):
        return file_bytes.decode("utf-8", errors="ignore")
    raise ValueError(f"Unsupported file type: {filename}")


def _extract_pdf(file_bytes: bytes) -> str:
    """ Return the plain text inside a PDF file. """
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(pages)

def chunk_text(text: str) -> list[str]:
    """ Split the text into chunks of 1000 characters. """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_text(text)