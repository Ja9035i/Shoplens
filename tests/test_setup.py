"""Checks that the project is set up safely."""

import sys
from pathlib import Path

import pytest

# This file is in tests/, so the project folder is one level above it.
ROOT = Path(__file__).resolve().parent.parent


def gitignore_lines() -> set[str]:
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    return {line.strip() for line in text.splitlines()}


def test_running_inside_virtual_environment():
    # In a virtual environment, sys.prefix points to .venv, not the main Python.
    assert sys.prefix != sys.base_prefix


@pytest.mark.parametrize("entry", ["/data/", ".env", ".venv/", "/models/","*.log"])
def test_gitignore_protects(entry):
    assert entry in gitignore_lines()
