"""Browser smoke test against the live local app (run from repository root)."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    options={'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}
    browser=p.chromium.launch(**options)
    page=browser.new_page(viewport={'width':1440,'height':1000}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8765/#playground')
    page.locator('input[name=trust_project]').check();page.locator('#lab-form button[type=submit]').click()
    expect(page.get_by_role('button',name='Inspect full report')).to_be_visible(timeout=120000)
    page.get_by_role('button',name='Inspect full report').click();expect(page.locator('#breadcrumb')).to_have_text('Overview')
    page.locator('nav a[href="#heatmap"]').click();expect(page.locator('.heat-row.marked').first).to_be_visible();page.locator('.heat-row.marked').first.click();expect(page.get_by_role('button',name='Inspect mutation').first).to_be_visible()
    page.locator('nav a[href="#operators"]').click();expect(page.locator('.operator-row').first).to_be_visible()
    page.locator('nav a[href="#insights"]').click();expect(page.get_by_text('Targeted testing recommendations')).to_be_visible()
    page.goto('http://127.0.0.1:8765/#xray');page.locator('#lab-project').fill(str(Path('bluffcheck').parent.resolve()));page.locator('#lab-form button[type=submit]').click();expect(page.locator('.graph-node').first).to_be_visible(timeout=15000)
    assert not errors,errors
    browser.close()
print('Engineering lab browser smoke test passed')
