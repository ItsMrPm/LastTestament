import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from last_testament.config import load_dotenv_file, load_settings, parse_dotenv_text


class TestDotEnv(unittest.TestCase):
    def test_parse(self):
        values = parse_dotenv_text(
            "# comment\n\nBOT_TOKEN=123:ABC\nEMPTY=\nQUOTED=\"hello world\"\nexport FOO=bar\nNOEQUALS\n"
        )
        self.assertEqual(values["BOT_TOKEN"], "123:ABC")
        self.assertEqual(values["EMPTY"], "")
        self.assertEqual(values["QUOTED"], "hello world")
        self.assertEqual(values["FOO"], "bar")
        self.assertNotIn("NOEQUALS", values)

    def test_load_settings_reads_env_file_in_cwd(self):
        with tempfile.TemporaryDirectory() as td:
            Path(td, ".env").write_text("BOT_TOKEN=999:test-token-from-file\n", encoding="utf-8")
            old_cwd = os.getcwd()
            try:
                os.chdir(td)
                with mock.patch.dict(os.environ, {}, clear=True):
                    settings = load_settings()
                    self.assertEqual(settings.bot_token, "999:test-token-from-file")
            finally:
                os.chdir(old_cwd)

    def test_real_env_wins_over_file(self):
        with tempfile.TemporaryDirectory() as td:
            Path(td, ".env").write_text("BOT_TOKEN=file-token\n", encoding="utf-8")
            old_cwd = os.getcwd()
            try:
                os.chdir(td)
                with mock.patch.dict(os.environ, {"BOT_TOKEN": "real-env-token"}, clear=True):
                    loaded = load_dotenv_file()
                    self.assertIsNotNone(loaded)
                    self.assertEqual(os.environ["BOT_TOKEN"], "real-env-token")
                    self.assertEqual(load_settings().bot_token, "real-env-token")
            finally:
                os.chdir(old_cwd)


if __name__ == "__main__":
    unittest.main()
