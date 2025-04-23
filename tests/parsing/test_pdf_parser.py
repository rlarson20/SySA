"""
Tests for the PDF parsing functionality.
"""
import pytest
from pathlib import Path

from sysa.parsing.pdf_parser import extract_text_from_pdf

# Define the path to the test data directory
TEST_DATA_DIR = Path(__file__).parent.parent / "test_data" / "pdf"

# --- Test Setup ---
# You will need to add actual PDF files to tests/test_data/pdf/
# For now, we'll create dummy files for the tests to run structurally.

@pytest.fixture(scope="module", autouse=True)
def create_dummy_files():
    """Creates dummy files needed for tests if they don't exist."""
    TEST_DATA_DIR.mkdir(parents=True, exist_ok=True)
    (TEST_DATA_DIR / "empty.pdf").touch(exist_ok=True)
    (TEST_DATA_DIR / "simple_text.pdf").touch(exist_ok=True) # Needs real content later
    (TEST_DATA_DIR / "non_pdf_file.txt").touch(exist_ok=True)
    # Add more complex dummy/real PDFs as needed

# --- Test Cases ---

def test_extract_text_from_non_existent_file():
    """
    Test that passing a non-existent file path returns None.
    """
    assert extract_text_from_pdf(Path("non_existent_file.pdf")) is None

def test_extract_text_from_non_pdf_file():
    """
    Test that passing a non-PDF file returns None.
    """
    non_pdf_path = TEST_DATA_DIR / "non_pdf_file.txt"
    assert extract_text_from_pdf(non_pdf_path) is None

def test_extract_text_from_simple_pdf():
    """
    Test basic text extraction from a simple PDF.
    Requires a real PDF file created in tests/test_data/pdf/simple_text.pdf
    """
    pdf_path = TEST_DATA_DIR / "simple_text.pdf"
    # Ensure the test file exists before running the assertion
    if not pdf_path.exists():
        pytest.skip(f"Test PDF file not found: {pdf_path}")

    text = extract_text_from_pdf(pdf_path)
    assert text is not None
    # Check for expected snippets - adjust if your PDF creation adds extra spaces/newlines
    assert "Hello PDF World" in text
    assert "This is a test document" in text

# TODO: Add more tests here for:
# - Encrypted PDFs (if handling is needed)
# - PDFs with images/complex layouts (to see what text is extracted)
# - Malformed PDFs
# - PDFs with metadata (if testing metadata extraction later)

# Placeholder test to ensure the file runs
def test_placeholder():
    assert True
