"""Optional real-browser layout, theme and navigation smoke; run with local server.
Does not execute code, upload files or replace feature-specific browser tests.
"""
import os
from playwright.sync_api import sync_playwright, expect

ROUTES = ['overview','new','projects','history','insights','explorer','arena','turbo','repair','heatmap','operators','git','labs','mirror','playground','benchmark','flaky','xray','guide']
BASE = 'http://127.0.0.1:8765/'

with sync_playwright() as p:
    options = {'executable_path': os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}
    browser = p.chromium.launch(**options)
    for width in (1440, 768, 390, 320):
        page = browser.new_page(viewport={'width':width,'height':900})
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(BASE)
        expect(page.locator('#screen h1').first).to_be_visible()
        assert page.evaluate("document.documentElement.dataset.theme") == 'light'
        assert page.evaluate("async () => {const faces=await document.fonts.load('650 16px Inter'); return faces.length>0 && faces.every(f=>f.status==='loaded')}")
        for theme in ('light','dark'):
            if theme == 'dark':
                page.locator('#theme').click()
                expect(page.locator('#theme')).to_have_attribute('aria-pressed','true')
            for route in ROUTES:
                page.evaluate('(route) => {location.hash=route}',route)
                # Hashchange is asynchronous; wait for the selected route's heading.
                page.wait_for_function('(route) => document.querySelector("#breadcrumb").textContent === ({overview:"Overview",new:"New analysis",projects:"Projects",history:"Analysis history",insights:"Findings",explorer:"Mutation explorer",arena:"AI Arena",turbo:"Turbo engine",repair:"Zero & AutoFix",heatmap:"Source heatmap",operators:"Operator analytics",git:"Git & CI",labs:"Engineering lab",mirror:"Mirror self-test",playground:"Mutation playground",benchmark:"Performance lab",flaky:"Flaky test detector",xray:"X-Ray Lite",guide:"Help & documentation"})[route]',arg=route)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 2'), (width,theme,route)
            if width <= 900:
                page.locator('#menu-toggle').click()
                expect(page.locator('#menu-close')).to_be_visible()
                page.locator('#menu-close').click()
                expect(page.locator('#menu-toggle')).to_have_attribute('aria-expanded','false')
        assert not errors,errors
        page.close()
    browser.close()
print('Redesign browser smoke passed')
