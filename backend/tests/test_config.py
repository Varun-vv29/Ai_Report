import os

import pytest

import config


@pytest.fixture
def env_file(tmp_path):
    path = tmp_path / ".env"
    path.write_text("GEMINI_API_KEY=from-file\n", encoding="utf-8")
    return path


def test_env_file_supplies_the_key(env_file):
    config.load_env(env_file)
    assert os.environ["GEMINI_API_KEY"] == "from-file"


def test_env_file_does_not_override_a_key_already_set(env_file, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "from-shell")
    config.load_env(env_file)
    assert os.environ["GEMINI_API_KEY"] == "from-shell"


def test_missing_env_file_is_fine(tmp_path):
    config.load_env(tmp_path / "missing.env")
    assert "GEMINI_API_KEY" not in os.environ
