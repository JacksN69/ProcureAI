"""Reconcile the published data audit profile when the local dataset is available."""
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw/ocel2-p2p.sqlite"


@pytest.mark.skipif(not DATA.exists(), reason="Local Zenodo dataset is unavailable")
@pytest.mark.real_data
def test_published_profile_matches_source():
    result = subprocess.run(
        [sys.executable, "-X", "utf8", str(ROOT / "scripts/inspect_ocel.py"), str(DATA)],
        check=True,
        capture_output=True,
        encoding="utf-8",
    )
    audit = (ROOT / "docs/DATA_AUDIT.md").read_text(encoding="utf-8")
    assert audit.rstrip().endswith(result.stdout.rstrip())
