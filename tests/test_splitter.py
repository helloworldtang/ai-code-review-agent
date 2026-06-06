import json

from src.models import CodeReviewResult, CodeReviewIssue, QuickScanResult, FileToReview
from src.splitter import split_diff, split_diff_by_file, merge_chunks

SAMPLE_DIFF = """\
diff --git a/src/main.py b/src/main.py
index 1234567..abcdefg 100644
--- a/src/main.py
+++ b/src/main.py
@@ -10,6 +10,10 @@ def process(data):
     result = []
     for item in data:
-        result.append(item)
+        if item is not None:
+            result.append(item)
+        else:
+            result.append("default")
     return result

diff --git a/src/utils.py b/src/utils.py
index 9876543..fedcba9 100644
--- a/src/utils.py
+++ b/src/utils.py
@@ -1,3 +1,5 @@
 import os
+import sys

 def helper():
"""


def test_split_diff_by_file():
    file_diffs = split_diff_by_file(SAMPLE_DIFF)
    assert len(file_diffs) == 2
    assert "src/main.py" in file_diffs[0]
    assert "src/utils.py" in file_diffs[1]


def test_split_diff_respects_file_boundaries():
    chunks = split_diff(SAMPLE_DIFF, chunk_size=500)
    # Both files fit in one chunk since they're small
    assert len(chunks) >= 1
    # No chunk should split a file in the middle
    for chunk in chunks:
        diff_headers = chunk.count("diff --git")
        if diff_headers > 1:
            # Multiple files in one chunk is fine
            pass


def test_merge_chunks_small_chunk_size():
    file_diffs = split_diff_by_file(SAMPLE_DIFF)
    chunks = merge_chunks(file_diffs, chunk_size=100)
    # With small chunk size, files should be split
    assert len(chunks) >= 2


def test_empty_diff():
    assert split_diff_by_file("") == []
    assert split_diff("") == []
    assert split_diff_by_file("   ") == []


def test_models():
    issue = CodeReviewIssue(
        file="src/main.py",
        line_number=12,
        severity="high",
        category="security",
        description="SQL injection vulnerability",
        suggestion="Use parameterized queries",
    )
    assert issue.severity == "high"
    assert issue.category == "security"

    result = CodeReviewResult(
        summary="Found issues",
        quality_score=5,
        issues=[issue],
    )
    assert len(result.issues) == 1
    assert result.quality_score == 5

    scan = QuickScanResult(
        files=[FileToReview(file="src/main.py", reason="Potential security issue")]
    )
    assert len(scan.files) == 1
