from sysa.parsing.html_parser import extract_html

SAMPLE = b"""<!doctype html>
<html><head><title>Intro to Probability</title></head>
<body>
  <nav><a href="/home">Home</a></nav>
  <h1>Intro to Probability</h1>
  <p>This course covers random variables, expectation, and the central limit theorem.</p>
  <p>The textbook is Ross, "A First Course in Probability", 9th edition.</p>
  <a href="syllabus.pdf">Syllabus PDF</a>
  <a href="https://other.edu/external">External</a>
  <script>alert('hi')</script>
</body></html>"""


def test_extract_basic_text():
    parsed = extract_html(SAMPLE, base_url="https://uni.edu/cs/intro-prob/")
    assert "central limit theorem" in parsed.text
    # Script content should be stripped.
    assert "alert" not in parsed.text


def test_extract_title():
    parsed = extract_html(SAMPLE)
    assert parsed.title == "Intro to Probability"


def test_extract_links_resolved():
    parsed = extract_html(SAMPLE, base_url="https://uni.edu/cs/intro-prob/")
    assert "https://uni.edu/cs/intro-prob/syllabus.pdf" in parsed.links
    assert "https://other.edu/external" in parsed.links


def test_extract_handles_bytes_with_bad_encoding():
    parsed = extract_html(b"<html><body>\x80\x81 word</body></html>")
    assert isinstance(parsed.text, str)


def test_extract_skips_javascript_and_anchor_only_links():
    html = b"""<html><body>
      <a href="#top">top</a>
      <a href="javascript:void(0)">js</a>
      <a href="mailto:x@y.com">mail</a>
      <a href="/real">real</a>
    </body></html>"""
    parsed = extract_html(html, base_url="https://uni.edu/")
    assert parsed.links == ["https://uni.edu/real"]
