from app.services.diff_parser import parse_diff


SAMPLE_DIFF = """diff --git a/src/app.py b/src/app.py
index abc..def 100644
--- a/src/app.py
+++ b/src/app.py
@@ -1,3 +1,10 @@
+def new_function():
+    pass
+
diff --git a/tests/test_app.py b/tests/test_app.py
new file mode 100644
--- /dev/null
+++ b/tests/test_app.py
@@ -0,0 +1,5 @@
+def test_new_function():
+    assert new_function() is None
"""


def test_parse_diff_extracts_files():
    files = parse_diff(SAMPLE_DIFF)
    assert len(files) == 2
    assert files[0].file_path == "src/app.py"
    assert files[0].language == "python"


def test_parse_diff_guesses_language():
    files = parse_diff("diff --git a/foo.js b/foo.js\n--- a/foo.js\n+++ b/foo.js\n@@ -1 +1 @@\n-var x=1\n+const x=1\n")
    assert files[0].language == "javascript"
