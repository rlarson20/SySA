from pathlib import Path

import docx as python_docx
import pytest

from sysa.parsing.dispatcher import extract


@pytest.fixture
def html_file(tmp_path):
    p = tmp_path / "page.html"
    p.write_text("<html><head><title>T</title></head><body><p>hello</p></body></html>")
    return p


@pytest.fixture
def docx_file(tmp_path):
    p = tmp_path / "doc.docx"
    d = python_docx.Document()
    d.add_paragraph("hello docx")
    d.save(str(p))
    return p


def test_dispatch_html_by_content_type(html_file):
    parsed = extract(html_file, content_type="text/html; charset=utf-8")
    assert parsed.kind == "html"
    assert "hello" in parsed.text


def test_dispatch_html_by_extension(html_file):
    parsed = extract(html_file, content_type=None)
    assert parsed.kind == "html"


def test_dispatch_docx_by_content_type(docx_file):
    parsed = extract(
        docx_file,
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    assert parsed.kind == "docx"
    assert "hello docx" in parsed.text


def test_dispatch_unknown(tmp_path):
    p = tmp_path / "thing.bin"
    p.write_bytes(b"\x00\x01\x02")
    parsed = extract(p, content_type="application/octet-stream")
    assert parsed.kind == "unknown"
    assert parsed.text == ""


def test_dispatch_html_via_mislabel(tmp_path):
    """Server says 'application/octet-stream' but file extension is .html."""
    p = tmp_path / "page.html"
    p.write_text("<html><body>hi</body></html>")
    parsed = extract(p, content_type="application/octet-stream")
    assert parsed.kind == "html"
