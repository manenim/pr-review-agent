from __future__ import annotations

from app.services.diff_parser import parse_diff

SAMPLE_DIFF = """diff --git a/src/main.py b/src/main.py
index 1234567..abcdef0 100644
--- a/src/main.py
+++ b/src/main.py
@@ -1,5 +1,7 @@
 import os
+import sys

 def main():
-    print("hello")
+    print("hello world")
+    return 0
"""

MULTI_FILE_DIFF = """diff --git a/a.py b/a.py
--- a/a.py
+++ b/a.py
@@ -1,3 +1,4 @@
 x = 1
+y = 2
 z = 3
diff --git a/b.py b/b.py
--- a/b.py
+++ b/b.py
@@ -1,2 +1,2 @@
-old = True
+new = True
"""

EMPTY_DIFF = ""


class TestDiffParser:
    def test_single_file_diff(self):
        result = parse_diff(SAMPLE_DIFF)
        assert len(result) == 1

        f = result[0]
        assert f.file == "src/main.py"
        assert len(f.added_lines) == 3
        assert len(f.removed_lines) == 1
        assert any("sys" in line.content for line in f.added_lines)
        assert any("hello world" in line.content for line in f.added_lines)
        assert any("hello" in line.content for line in f.removed_lines)

    def test_multi_file_diff(self):
        result = parse_diff(MULTI_FILE_DIFF)
        assert len(result) == 2
        assert result[0].file == "a.py"
        assert result[1].file == "b.py"

    def test_line_numbers(self):
        result = parse_diff(SAMPLE_DIFF)
        f = result[0]

        added_numbers = [line.number for line in f.added_lines]
        assert 2 in added_numbers

    def test_empty_diff(self):
        result = parse_diff(EMPTY_DIFF)
        assert result == []

    def test_line_mapping(self):
        result = parse_diff(SAMPLE_DIFF)
        f = result[0]
        assert len(f.line_mapping) > 0

    def test_to_dict(self):
        result = parse_diff(SAMPLE_DIFF)
        d = result[0].to_dict()
        assert "file" in d
        assert "added_lines" in d
        assert "removed_lines" in d
        assert "context" in d
        assert "line_mapping" in d
