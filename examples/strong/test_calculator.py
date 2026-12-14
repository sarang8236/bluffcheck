from calculator import add, eligible

def test_add():
    assert add(3, 2) == 5
    assert add(-4, 1) == -3

def test_eligible():
    assert eligible(18) is True
    assert eligible(17) is False
    assert eligible(19) is True
