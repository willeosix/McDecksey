"""Smoke test for extract_tokens.py on a reference PDF when available."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest


def test_extract_tokens_single_pdf_smoke(
    tmp_path: Path,
    repo_root: Path,
    skill_dir: Path,
    schema_path: Path,
) -> None:
    """Run extract_tokens.py on one PDF from workspace/source_decks if present."""
    source_dir = repo_root / "workspace" / "source_decks"
    pdfs = sorted(source_dir.glob("*.pdf")) if source_dir.exists() else []
    if not pdfs:
        pytest.skip("No sample PDFs in workspace/source_decks/")

    out_json = tmp_path / "extracted.json"
    cmd = [
        sys.executable,
        str(skill_dir / "scripts" / "extract_tokens.py"),
        "--input",
        str(pdfs[0]),
        "--output",
        str(out_json),
        "--max-pages-per-deck",
        "5",
        "--schema",
        str(schema_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"extract_tokens.py failed:\n{proc.stdout}\n{proc.stderr}"

    data = json.loads(out_json.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=data, schema=schema)
