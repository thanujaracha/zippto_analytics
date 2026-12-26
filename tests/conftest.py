import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests"), str(ROOT / "app")]


@pytest.fixture(scope="session")
def raw_folder(tmp_path_factory):
    """A private folder for the unzipped files, so test files can run at the same time."""
    return tmp_path_factory.mktemp("raw")


@pytest.fixture(scope="session")
def con(raw_folder):
    """A fresh database built from the raw zip, shared by all tests."""
    import build
    return build.build_database(raw_folder)


@pytest.fixture(scope="session")
def saved():
    """Read a saved result file by name."""
    return lambda name: pd.read_csv(ROOT / "results" / f"{name}.csv")
