"""Optional browser smoke test against a running local server. Requires Playwright."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect

with TemporaryDirectory() as d:
    root=Path(d)
    (root/'eligibility.py').write_text('def eligible(age: int):\n    return age >= 18\n')
    (root/'test_eligibility.py').write_text('from eligibility import eligible\ndef test_adult(): assert eligible(21) is True\n')
    with sync_playwright() as p:
        options={'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}
        browser=p.chromium.launch(**options)
        page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:8765/#new',timeout=12000)
        page.locator('#project').fill(d)
        page.locator('#run-form input[name=trust_project]').check()
        page.locator('#run-form button[type=submit]').click()
        expect(page.locator('#breadcrumb')).to_have_text('Overview',timeout=60000)
        page.locator('a[data-nav=repair]').click()
        page.locator('#repair-mutant').select_option(label='eligibility.py:2 · eligible · comparison')
        page.locator('#repair-form input[name=trust_project]').check()
        page.locator('#repair-form button[type=submit]').click()
        expect(page.get_by_text('03 / Verified test improvement')).to_be_visible(timeout=120000)
        with page.expect_download() as dl:page.get_by_role('button',name='Download patch').click()
        assert dl.value.suggested_filename.endswith('.patch')
        assert not errors,errors
        browser.close()
print('Repair browser smoke passed')
