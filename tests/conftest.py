"""Shared pytest fixtures and path helpers for the McDecksey regression suite."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / ".agents" / "skills" / "mcdecksey"
SCRIPTS_DIR = SKILL_DIR / "scripts"
RESOURCES_DIR = SKILL_DIR / "resources"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def skill_dir() -> Path:
    return SKILL_DIR


@pytest.fixture(scope="session")
def schema_path() -> Path:
    return RESOURCES_DIR / "style_tokens.schema.json"


@pytest.fixture(scope="session")
def tokens_path() -> Path:
    return REPO_ROOT / "style_tokens.json"


@pytest.fixture(scope="session")
def showcase_spec_path() -> Path:
    return SKILL_DIR / "examples" / "showcase_deck_spec.json"
