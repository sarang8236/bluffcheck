from billing import invoice

def test_gold():
    assert invoice('gold', 100) == '₹85'

def test_regular():
    assert invoice('regular', 100) == '₹105'
