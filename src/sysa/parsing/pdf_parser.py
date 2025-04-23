"""
Handles parsing of PDF syllabus files.
"""
import logging
from pathlib import Path
from typing import Optional

from pypdf import PdfReader # Use the maintained pypdf library

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: Path) -> Optional[str]:
    """
    Extracts text content from a given PDF file.

    Args:
        file_path: Path object pointing to the PDF file.

    Returns:
        The extracted text content as a single string, or None if
        extraction fails or the file is invalid.
    """
    if not file_path.is_file() or file_path.suffix.lower() != ".pdf":
        logger.error(f"Invalid file provided: {file_path}")
        return None

    try:
        reader = PdfReader(file_path)
        text_parts = [page.extract_text() for page in reader.pages]
        # Filter out potential None returns from extract_text() if a page has no text
        full_text = "\n".join(part for part in text_parts if part)
        return full_text
    except Exception as e:
        logger.error(f"Failed to parse PDF {file_path}: {e}", exc_info=True)
        return None

# Future functions for metadata extraction etc. can go here.
