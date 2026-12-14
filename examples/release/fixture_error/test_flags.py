import pytest
from flags import ready

@pytest.fixture
def prepared():
    if not ready():
        raise RuntimeError("Setup unavailable")

def test_ready(prepared):
    assert ready()
