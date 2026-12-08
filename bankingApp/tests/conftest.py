##Module imports
import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

##Folder paths so the app modules can be imported
APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR / "backend"))
sys.path.insert(0, str(APP_DIR / "backend" / "databases"))

###Point the app at a throwaway database BEFORE anything imports ingestDB,
###so running the tests can never touch the real ingestDB.db
IMPORT_DIR = tempfile.mkdtemp(prefix="bankingApp-tests-")
atexit.register(shutil.rmtree, IMPORT_DIR, ignore_errors=True)
os.environ["INGEST_DB_PATH"] = str(Path(IMPORT_DIR) / "import.db")

import ingestDB


###Fresh, empty database file for every test
@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(ingestDB, "DB_PATH", str(tmp_path / "test.db"))

    ingestDB.createTable()
    ingestDB.addPaymentColumn()
    ingestDB.createCardsTable()
    return ingestDB


###Adds a card the same way the "New Credit Card" option does
@pytest.fixture
def add_card(db):
    def add(name, debt, limit, day="2026-11-01"):
        util = round((debt / limit) * 100, 2)
        db.intake(name, limit)
        db.initTable(day, debt, name, util, "Opening balance", debt, limit)

    return add


###Current (total, limit, utilization) for one card
@pytest.fixture
def card_state(db):
    def state(name):
        for CCard, total, CLimit, utilization in db.latestCardData():
            if CCard == name:
                return total, CLimit, utilization
        return None

    return state
