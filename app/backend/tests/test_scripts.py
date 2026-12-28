import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent
SCRIPTS = sorted(
    path.stem
    for path in (BACKEND / "scripts").glob("*.py")
    if "AsyncSessionLocal" in path.read_text(encoding="utf-8")
)


@pytest.mark.parametrize("script", SCRIPTS)
def test_script_knows_every_table(script):
    """A script that uses the database but hasn't loaded every model crashes on its first query.

    Each one gets its own process, because the tests have already loaded all the models.
    """
    code = (
        f"import scripts.{script}; from db.session import Base; "
        "Base.metadata.tables and Base.metadata.sorted_tables"
    )

    result = subprocess.run(
        [sys.executable, "-c", code], cwd=BACKEND, capture_output=True, text=True
    )

    assert result.returncode == 0, result.stderr
