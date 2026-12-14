from prices import total

def test_positive():
    assert total(3, 2) == 5

def test_same_behavior():
    assert total(3, 2) == 5

def test_negative():
    assert total(-3, 2) == -1
