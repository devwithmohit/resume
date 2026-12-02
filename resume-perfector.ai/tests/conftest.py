import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from data import store


@pytest.fixture
def temp_db(tmp_path):
    db_file = str(tmp_path / "test_resume_perfector.db")
    store.init_db(db_path=db_file)
    return db_file
