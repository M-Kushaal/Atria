from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(); page=b.new_page(viewport={'width':375,'height':900});page.goto('http://127.0.0.1:8787')
 page.get_by_label('Find a consultation').fill('no-case-can-match-this')
 page.get_by_text('No matching consultations. Clear the search to see all cases.').wait_for()
 assert page.locator('.case:visible').count()==0
 page.get_by_label('Find a consultation').fill('')
 assert page.locator('.case:visible').count()>0
 page.screenshot(path='docs/qa/workspace-mobile-latest.png',full_page=True)
 print('PASS: live consultation filtering, empty results recovery, mobile screenshot')
 b.close()
