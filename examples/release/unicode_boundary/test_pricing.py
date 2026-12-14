from pricing import शुल्क

def test_zero():
    assert शुल्क(0) == "₹0"

def test_price():
    assert शुल्क(5) == "₹7"
