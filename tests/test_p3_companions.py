"""Regression tests for P3 companion HTML exports and extensible style profiles."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image


def test_export_companions_speaker_script_and_preread_memo(
    tmp_path: Path,
    skill_dir: Path,
) -> None:
    """Verify export_companions.py emits print-ready speaker script and pre-read memo HTML with embedded images."""
    preview_dir = tmp_path / "preview"
    preview_dir.mkdir()
    Image.new("RGB", (320, 180), (5, 28, 44)).save(str(preview_dir / "slide_01.png"))
    Image.new("RGB", (320, 180), (0, 119, 182)).save(str(preview_dir / "slide_02.png"))

    spec = {
        "meta": {
            "title": "Riset Mobilitas Urban",
            "subtitle": "Studi Kasus Jabodetabek",
            "language": "id",
            "author": "Tim Riset",
            "date": "2026",
        },
        "slides": [
            {
                "id": "s01",
                "archetype": "cover_dark",
                "notes": "Buka presentasi dengan ringkasan tujuan riset.",
                "content": {"title": "Riset Mobilitas Urban"},
            },
            {
                "id": "s02",
                "archetype": "multi_column",
                "kicker": "TEMUAN UTAMA",
                "action_title": "Integrasi bus pengumpan menaikkan okupansi 34%",
                "source": "Survei Lapangan 2025",
                "key_takeaway": "Prioritaskan 5 koridor komuter utama pada kuartal pertama.",
                "notes": "Tekankan bahwa data ini berasal dari 420 responden harian.",
                "content": {"columns": []},
            },
        ],
    }
    spec_file = tmp_path / "deck_spec.json"
    spec_file.write_text(json.dumps(spec), encoding="utf-8")

    script_out = tmp_path / "speaker_script.html"
    memo_out = tmp_path / "preread_memo.html"
    proc = subprocess.run(
        [
            sys.executable,
            str(skill_dir / "scripts" / "export_companions.py"),
            "--spec",
            str(spec_file),
            "--preview-dir",
            str(preview_dir),
            "--out-script",
            str(script_out),
            "--out-memo",
            str(memo_out),
            "--embed-images",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    script_html = script_out.read_text(encoding="utf-8")
    memo_html = memo_out.read_text(encoding="utf-8")

    assert "Catatan Pembicara" in script_html
    assert "data:image/png;base64," in script_html
    assert "Buka presentasi" in script_html

    assert "Daftar Sumber" in memo_html
    assert "Survei Lapangan 2025" in memo_html
    assert "Prioritaskan 5 koridor" in memo_html


def test_style_profile_mckinsey_cli(tmp_path: Path, skill_dir: Path) -> None:
    """Verify --style-profile mckinsey resolves resources/profiles/mckinsey.json cleanly."""
    spec = {
        "meta": {"title": "Profile Smoke"},
        "slides": [
            {"id": "s01", "archetype": "cover_dark", "content": {"title": "Profile Smoke Test"}}
        ],
    }
    spec_file = tmp_path / "spec.json"
    spec_file.write_text(json.dumps(spec), encoding="utf-8")
    out_pptx = tmp_path / "out.pptx"

    proc = subprocess.run(
        [
            sys.executable,
            str(skill_dir / "scripts" / "build_deck.py"),
            "--spec",
            str(spec_file),
            "--style-profile",
            "mckinsey",
            "--out-pptx",
            str(out_pptx),
            "--validate",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert out_pptx.is_file()
