from playwright.sync_api import sync_playwright
import httpx
base='http://127.0.0.1:8787'
with sync_playwright() as p:
 b=p.chromium.launch(); page=b.new_page()
 c=httpx.post(base+'/api/cases',json={'alias':'QA edit recovery','age':35,'note':'Synthetic consultation for recovery verification.'}).json()
 page.goto(base+'/#/case/'+c['id']);page.get_by_role('button',name='Edit facts',exact=True).click()
 page.get_by_label('Case name or alias').fill('QA corrected after reload');page.reload()
 page.get_by_role('button',name='Save & confirm facts').click()
 page.wait_for_url('**/#/case/'+c['id'])
 assert httpx.get(base+'/api/cases/'+c['id']).json()['intake']['alias']=='QA corrected after reload'
 page.get_by_role('button',name='Edit facts',exact=True).click();page.get_by_label('Case name or alias').fill('Unsaved correction')
 page.goto(base+'/#/');page.get_by_role('link',name='New consultation',exact=False).click()
 assert page.get_by_label('Case name or alias').input_value()==''
 print('PASS: edit reload updates original case; new consultation cannot update prior case')
 b.close()
