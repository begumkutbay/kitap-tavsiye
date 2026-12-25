import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


@pytest.fixture
def depo(tmp_path):
    from kitap.depo import Depo

    d = Depo(tmp_path / "test.db")
    yield d
    d.kapat()


@pytest.fixture
def kullanici(depo):
    return depo.kayit_ol("Deneme", "gizli123")
