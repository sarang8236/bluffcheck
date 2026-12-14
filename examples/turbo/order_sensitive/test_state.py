import state

def test_01_prepare():
    state.ready = True

def test_02_value():
    # Deliberately order-dependent; Turbo may move it before preparation.
    assert state.ready
    assert state.value() > 0
