import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.ingestion.chunking.splitter import chunk_text
from app.ingestion.loaders.load_factory import LoaderFactory

TRUE_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "true_data")
NOISY_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "noisy_data")
NOISY_ALLOWED_EXTS = {".pptx", ".docx", ".txt"}


def parse_file(file_path: str) -> str:
    """
    Parse a file using the appropriate loader from LoaderFactory.
    Returns the extracted text content.
    """
    loader_class = LoaderFactory.get_loader(file_path)
    
    if loader_class is None:
        return ""
    
    try:
        loader = loader_class()
        text = loader.load(file_path)
        return text if text else ""
    except Exception:
        return ""


def load_all_chunks() -> list[dict]:
    """
    Returns all chunks tagged with source filename and whether they are noise.
    Used by the eval pipeline to understand what context the RAG system draws from.
    """
    results = []

    # Process true data files
    for fname in sorted(os.listdir(TRUE_DATA_DIR)):
        fpath = os.path.join(TRUE_DATA_DIR, fname)
        if not os.path.isfile(fpath):
            continue
        
        text = parse_file(fpath)
        if text:
            for chunk in chunk_text(text):
                results.append({"text": chunk, "source": fname, "is_noise": False})

    # Process noisy data files (only allowed extensions)
    for fname in sorted(os.listdir(NOISY_DATA_DIR)):
        ext = os.path.splitext(fname)[1].lower()
        if ext not in NOISY_ALLOWED_EXTS:
            continue
        
        fpath = os.path.join(NOISY_DATA_DIR, fname)
        if not os.path.isfile(fpath):
            continue
        
        text = parse_file(fpath)
        if text:
            for chunk in chunk_text(text):
                results.append({"text": chunk, "source": fname, "is_noise": True})

    return results