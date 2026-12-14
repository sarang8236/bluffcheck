"""Optional browser workflow against a running local server; requires Playwright."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    options={'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}
    browser=p.chromium.launch(**options)
    page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8765/#turbo',timeout=12000)
    page.locator('#turbo-project').fill(str(Path('examples/turbo/billing').resolve()))
    page.locator('#turbo-form input[name=max_mutants]').fill('2')
    page.locator('#turbo-form input[name=trust_project]').check()
    page.locator('#turbo-form button[type=submit]').click()
    expect(page.get_by_role('heading',name='Measured comparison')).to_be_visible(timeout=120000)
    expect(page.get_by_text('Turbo · warm cache',exact=True)).to_be_visible()
    with page.expect_download() as download:page.get_by_role('button',name='Export evidence').click()
    assert download.value.suggested_filename.endswith('.json')
    page.goto('http://127.0.0.1:8765/#new')
    page.locator('summary').first.click()
    expect(page.locator('#reuse-cache')).to_be_disabled()
    page.locator('#turbo-mode').check();expect(page.locator('#reuse-cache')).to_be_enabled()
    page.locator('#reuse-cache').check();page.locator('#turbo-mode').uncheck();expect(page.locator('#reuse-cache')).not_to_be_checked()
    assert not errors,errors
    browser.close()
print('Turbo browser smoke passed')
