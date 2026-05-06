from sysa.discovery.filters import is_candidate_url


def test_pdf_with_syllabus_keyword():
    matched, reason = is_candidate_url(
        "https://uni.edu/cs/files/syllabus_fall23.pdf"
    )
    assert matched
    assert reason == "extension"


def test_bare_pdf_extension_matches():
    matched, reason = is_candidate_url("https://uni.edu/files/lecture-notes.pdf")
    assert matched
    assert reason == "extension"


def test_course_code():
    matched, reason = is_candidate_url("https://uni.edu/cs145/")
    assert matched
    assert reason == "course_code"


def test_path_boost_courses():
    matched, reason = is_candidate_url("https://uni.edu/courses/foo/")
    assert matched
    assert reason == "path_boost"


def test_keyword_curriculum():
    matched, reason = is_candidate_url("https://uni.edu/curriculum/index.html")
    assert matched
    assert reason in ("path_boost", "keyword")


def test_no_match():
    matched, reason = is_candidate_url("https://uni.edu/news/2023/sports/")
    assert not matched
    assert reason == "none"


def test_empty_url():
    matched, reason = is_candidate_url("")
    assert not matched
    assert reason == "none"
