from eligibility import allowed

def test_adult():
    assert allowed(25) is True
