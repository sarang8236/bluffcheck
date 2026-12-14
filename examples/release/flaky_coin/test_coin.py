from coin import draw

def test_intentionally_flaky():
    assert draw() == 0
