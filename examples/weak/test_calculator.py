from calculator import add, eligible

def test_add():
    assert add(0, 0) == 0

def test_eligible():
    assert eligible(30)
