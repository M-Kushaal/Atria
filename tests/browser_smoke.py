from playwright.sync_api import sync_playwright
from pathlib import Path
Path('docs/qa').mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto('http://127.0.0.1:8787')
    page.get_by_role('heading',name='A little clarity. Better care.').wait_for()
    page.screenshot(path='docs/qa/workspace-desktop.png',full_page=True)
    page.get_by_role('button',name='Explore a sample case').click()
    page.get_by_role('button',name='Save & confirm facts').click()
    page.get_by_role('button',name='Confirm facts & check safety').wait_for()
    page.screenshot(path='docs/qa/confirm-desktop.png',full_page=True)
    page.get_by_role('button',name='Confirm facts & check safety').click()
    page.get_by_role('heading',name='Yukti safety review').wait_for(timeout=110000)
    page.get_by_label('Rationale and next steps').fill('Synthetic review: hold until missing context and evidence are verified.')
    page.get_by_role('button',name='Save review decision').click()
    page.get_by_text('Review saved',exact=True).wait_for()
    for width in [320,375,768,1280]:
        page.set_viewport_size({'width':width,'height':900})
        page.goto('http://127.0.0.1:8787/#/')
        page.get_by_role('heading',name='A little clarity. Better care.').wait_for()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
    page.screenshot(path='docs/qa/workspace-1280.png',full_page=True)
    assert not errors,errors
    print('PASS: consultation, safety review, saved decision, four viewport overflow checks, no JS errors')
    browser.close()
