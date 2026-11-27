from playwright.sync_api import sync_playwright
import httpx
base='http://127.0.0.1:8787'
with sync_playwright() as p:
 b=p.chromium.launch();page=b.new_page()
 c=httpx.post(base+'/api/cases',json={'alias':'QA protected draft','age':30,'note':'Synthetic recovery test consultation.'}).json()
 page.goto(base+'/#/case/'+c['id']);page.get_by_role('button',name='Edit facts',exact=True).click();page.get_by_label('Case name or alias').fill('Correction to keep')
 page.goto(base+'/#/');page.on('dialog',lambda d:d.dismiss());page.get_by_role('link',name='New consultation',exact=False).click()
 page.wait_for_url('**/#/edit/'+c['id']);assert page.get_by_label('Case name or alias').input_value()=='Correction to keep'
 page.goto(base+'/#/case/'+c['id']);page.get_by_role('button',name='Confirm facts & check safety').click();page.get_by_role('heading',name='Yukti safety review').wait_for()
 page.get_by_role('link',name='Record review',exact=False).click();assert page.evaluate('document.activeElement.id')=='review-heading'
 page.goto(base+'/#/help');page.get_by_role('heading',name='Assessment field guide').wait_for()
 print('PASS: cancelled replacement retains correction; review jump moves focus; field guide renders')
 b.close()
