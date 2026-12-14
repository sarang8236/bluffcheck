import time
from shipping import fee

def test_slow_unrelated():
    # Intentional short delay for benchmarking.
    time.sleep(0.2)
    assert 'ready'.upper() == 'READY'

def test_heavy():
    assert fee(15) == 30

def test_light():
    assert fee(10) == 10
