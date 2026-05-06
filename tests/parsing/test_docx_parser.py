from pathlib import Path

import docx as python_docx
import pytest

from sysa.parsing.docx_parser import extract_text_from_docx

TEST_DATA = Path(__file__).parent.parent / "test_data" / "docx"


@pytest.fixture(scope="module")
def sample_docx(tmp_path_factory):
    """Create a minimal valid .docx fixture on the fly."""
    target = tmp_path_factory.mktemp("docx") / "syllabus.docx"
    doc = python_docx.Document()
    doc.add_heading("CS 145 Syllabus", level=1)
    doc.add_paragraph("Instructor: Dr. Smith")
    doc.add_paragraph("Topics: graphs, trees, hashing.")
    table = doc.add_table(rows=2, cols=2)
    table.rows[0].cells[0].text = "Week"
    table.rows[0].cells[1].text = "Topic"
    table.rows[1].cells[0].text = "1"
    table.rows[1].cells[1].text = "Intro"
    doc.save(str(target))
    return target


def test_extract_from_real_docx(sample_docx):
    text = extract_text_from_docx(sample_docx)
    assert text is not None
    assert "CS 145 Syllabus" in text
    assert "Dr. Smith" in text
    assert "graphs, trees, hashing" in text
    assert "Week | Topic" in text


def test_non_docx_returns_none(tmp_path):
    p = tmp_path / "not_a_docx.txt"
    p.write_text("hi")
    assert extract_text_from_docx(p) is None


def test_missing_returns_none(tmp_path):
    assert extract_text_from_docx(tmp_path / "missing.docx") is None
