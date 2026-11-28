import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest import mock

import main

DATA = os.path.join(os.path.dirname(__file__), "data")
SAMPLES = os.path.join(os.path.dirname(__file__), "..", "data")


class TestCommandLine(unittest.TestCase):

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.folder.name, "result.json")

    def tearDown(self):
        self.folder.cleanup()

    def run_cli(self, *args):
        """Run main.main() with the given arguments; return (exit code, printed text)."""
        printed = io.StringIO()
        with mock.patch("sys.argv", ["main.py", *args]):
            with contextlib.redirect_stdout(printed):
                code = main.main()
        return code, printed.getvalue()

    def read_output(self):
        with open(self.out, encoding="utf-8") as file:
            return json.load(file)

    def test_input_and_output_options(self):
        code, text = self.run_cli(
            "--input", os.path.join(DATA, "case01.txt"), "--output", self.out
        )
        self.assertEqual(code, 0)
        self.assertIn(self.out, text)
        result = self.read_output()
        self.assertEqual(result["status"], "SUCCESS")
        self.assertAlmostEqual(result["solution"]["x1"], 0.0, places=4)
        self.assertAlmostEqual(result["solution"]["x2"], 1.0, places=4)
        self.assertAlmostEqual(result["solution"]["x3"], 2.0, places=4)

    def test_default_precision_is_four(self):
        self.run_cli("--input", os.path.join(DATA, "case04.txt"), "--output", self.out)
        self.assertEqual(self.read_output()["solution"]["x"], 0.3333)

    def test_custom_precision(self):
        self.run_cli(
            "--input", os.path.join(DATA, "case04.txt"),
            "--output", self.out,
            "--precision", "6",
        )
        self.assertEqual(self.read_output()["solution"]["x"], 0.333333)

    def test_no_solution_file_gives_error_json_and_exit_1(self):
        code, text = self.run_cli(
            "--input", os.path.join(SAMPLES, "sample_no_solution.txt"),
            "--output", self.out,
        )
        self.assertEqual(code, 1)
        self.assertIn("Could not solve", text)
        result = self.read_output()
        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["error_type"], "InconsistentSystemException")

    def test_missing_input_file_gives_error_json_and_exit_1(self):
        missing = os.path.join(self.folder.name, "nope.txt")
        code, _ = self.run_cli("--input", missing, "--output", self.out)
        self.assertEqual(code, 1)
        self.assertEqual(self.read_output()["error_type"], "FileNotFoundError")

    def test_non_integer_precision_is_rejected(self):
        with self.assertRaises(SystemExit) as ctx:
            with contextlib.redirect_stderr(io.StringIO()):
                self.run_cli("--precision", "abc")
        self.assertEqual(ctx.exception.code, 2)

    def test_negative_precision_is_rejected(self):
        with self.assertRaises(SystemExit) as ctx:
            with contextlib.redirect_stderr(io.StringIO()):
                self.run_cli("--precision", "-1", "--output", self.out)
        self.assertEqual(ctx.exception.code, 2)
        self.assertFalse(os.path.exists(self.out))


if __name__ == "__main__":
    unittest.main()