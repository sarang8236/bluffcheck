"""Run after launching BluffCheck; optional Playwright, not a runtime dependency."""
import os
from playwright.sync_api import sync_playwright, expect
with sync_playwright() as p:
    options={'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}
    browser=p.chromium.launch(**options)
    page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8765/#arena',timeout=12000)
    page.locator('#arena-demo').click()
    page.locator('#arena-form input[name=trust_project]').check()
    page.locator('#arena-form button[type=submit]').click()
    expect(page.get_by_role('heading',name='Benchmark results')).to_be_visible(timeout=120000)
    expect(page.locator('.arena-rank').first).to_contain_text('Boundary suite')
    with page.expect_download() as d:page.get_by_role('button',name='Export evidence JSON').click()
    assert d.value.suggested_filename.endswith('.json')
    page.locator('#arena-replay').click()
    expect(page.locator('#arena-form input[name=trust_project]')).not_to_be_checked()
    assert not errors,errors
    browser.close()
print('Arena browser smoke passed')
