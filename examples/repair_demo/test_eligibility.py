from eligibility import eligible


def test_adult():
    assert eligible(21) is True
