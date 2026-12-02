from pathlib import Path
import json
import subprocess
import sys
import unittest

from doc_runbook import audit


class AuditTests(unittest.TestCase):
    def test_posix_and_powershell(self):
        text = (
            "# Commands\n"
            "\x60\x60\x60bash\n"
            "$ printf %s <PROJECT>\n"
            "tool –switch “smart”\u00a0\n"
            "printf x \\  \n"
            "\x60\x60\x60\n"
            "~~~~ps1\n"
            "PS C:\\Project> Write-Output x \x60\n"
            "~~~~\n"
        )
        findings = list(audit("guide.md", text))
        self.assertEqual(
            [(item.line, item.code) for item in findings],
            [(3, "PROMPT"), (3, "PLACEHOLDER"), (4, "INVISIBLE"), (4, "SMART_QUOTE"),
             (4, "SMART_DASH"), (5, "CONTINUATION_SPACE"), (8, "PROMPT"),
             (8, "CONTINUATION_END")],
        )

    def test_nested_different_fence_and_transcript(self):
        text = "\x60\x60\x60\x60markdown\n\x60\x60\x60bash\n$ foo\n\x60\x60\x60\n\x60\x60\x60\x60\n~~~console\n$ foo\n~~~"
        self.assertEqual(list(audit("guide.md", text)), [])
        self.assertEqual([item.code for item in audit("guide.md", text, lint_transcripts=True)],
                         ["TRANSCRIPT"])

    def test_even_backslashes_and_placeholders(self):
        text = "\x60\x60\x60bash\nprintf %s <PROJECT> \\\\\n\x60\x60\x60"
        self.assertEqual(list(audit("guide.md", text, check_placeholders=False)), [])

    def test_unclosed_fence(self):
        findings = list(audit("guide.md", "~~~bash\nprintf %s hi\n"))
        self.assertEqual([(item.code, item.line) for item in findings], [("UNCLOSED_FENCE", 1)])

    def test_cli_returns_json_and_nonzero(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run([sys.executable, "doc_runbook.py", "examples", "--format", "json"],
                                cwd=root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["format_version"], 1)
        self.assertEqual(payload["files_checked"], 2)


if __name__ == "__main__":
    unittest.main()
