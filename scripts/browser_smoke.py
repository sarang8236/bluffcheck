"""Customer workflow smoke test; run against a clean local server from repo root."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    options={'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}
    browser=p.chromium.launch(**options)
    page=browser.new_page(viewport={'width':1440,'height':1000}); errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8765/#new')
    page.locator('#project').fill(str(Path('examples/weak').resolve()))
    page.get_by_role('button',name='Check folder').click()
    expect(page.get_by_text('1 Python source files')).to_be_visible()
    page.locator('input[name=trust_project]').check()
    page.get_by_role('button',name='Start analysis').click()
    expect(page.get_by_text('33.33%',exact=True).first).to_be_visible(timeout=60000)
    page.get_by_role('link',name='Review findings').click()
    expect(page.get_by_text('File-level breakdown')).to_be_visible()
    page.get_by_role('button',name='calculator.py').click()
    expect(page.locator('#search')).to_have_value('calculator.py')
    page.get_by_role('link',name='Projects',exact=True).click()
    page.get_by_role('button',name='Run again').first.click()
    expect(page.locator('#project')).to_have_value(str(Path('examples/weak').resolve()))
    expect(page.locator('input[name=trust_project]')).not_to_be_checked()
    page.get_by_role('link',name='Analysis history').click()
    page.locator('#history-search').fill('missing'); expect(page.get_by_text('No matching analysis runs')).to_be_visible()
    page.keyboard.press('Control+k'); expect(page.locator('#palette')).to_be_visible()
    page.locator('#palette-query').fill('overview'); page.locator('#palette-results a').click(); expect(page.locator('#breadcrumb')).to_have_text('Overview')
    assert not errors,errors
    browser.close()
print('Browser smoke test passed')
