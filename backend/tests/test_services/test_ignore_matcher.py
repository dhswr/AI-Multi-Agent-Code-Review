from app.services.ignore_matcher import should_ignore, filter_ignored_files


def test_should_ignore_markdown():
    assert should_ignore("README.md", ["*.md"]) is True


def test_should_not_ignore_python():
    assert should_ignore("src/main.py", ["*.md", "docs/**"]) is False


def test_should_ignore_vendor():
    assert should_ignore("vendor/lib/foo.py", ["vendor/**"]) is True


def test_filter_ignored_files():
    files = ["src/main.py", "README.md", "vendor/lib.py", "doc/guide.md"]
    patterns = ["*.md", "vendor/**", "doc/**"]
    result = filter_ignored_files(files, patterns)
    assert result == ["src/main.py"]
