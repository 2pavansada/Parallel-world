import json
from pathlib import Path

import pytest


@pytest.fixture
def sample():
    directory = Path(__file__).resolve().parents[1] / "shared" / "fixtures"

    def read(name):
        return json.loads((directory / f"sample-{name}.json").read_text(encoding="utf-8"))

    return read
