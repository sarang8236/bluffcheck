from billing import total, discount

def test_total():
    assert total(4, 3) == 12

def test_total_duplicate():
    assert total(4, 3) == 12

def test_discount():
    assert discount(25) == 15
