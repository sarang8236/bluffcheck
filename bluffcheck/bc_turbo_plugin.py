"""Internal pytest plugin: collect test coverage contexts and prioritize known tests."""
import json
import pytest


def pytest_addoption(parser):
    parser.addoption('--bc-priority', default=None)
    parser.addoption('--bc-contexts', action='store_true', default=False)


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config, items):
    path = config.getoption('--bc-priority')
    if path:
        with open(path, encoding='utf-8') as f:
            priority = set(json.load(f))
        # Stable partition, never deselect a test.
        items.sort(key=lambda item: item.nodeid not in priority)


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_protocol(item, nextitem):
    cov = None
    if item.config.getoption('--bc-contexts'):
        import coverage
        cov = coverage.Coverage.current()
        if cov is not None:
            cov.switch_context(item.nodeid)
    try:
        yield
    finally:
        if cov is not None:
            cov.switch_context('')
