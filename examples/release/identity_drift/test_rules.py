import pytest
from rules import eligible

@pytest.mark.parametrize("age", [18], ids=[str(eligible(18))])
def test_threshold(age):
    assert eligible(age) is True
