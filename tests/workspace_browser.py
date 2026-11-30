import json
"""Browser checks against a temporary database and a private test server."""
from pathlib import Path
import sys
import tempfile
import threading
import time
import socket
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app as workspace
import auth
import uvicorn
from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as directory:
    old_root,old_db=workspace.ROOT,auth.DATABASE
    workspace.ROOT=Path(directory)
    auth.DATABASE=workspace.ROOT/'atria.sqlite3'
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    server=uvicorn.Server(uvicorn.Config(workspace.app,host='127.0.0.1',port=port,log_level='error'))
    thread=threading.Thread(target=server.run,daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started: break
            time.sleep(.05)
        with sync_playwright() as playwright:
            browser=playwright.chromium.launch()
            page=browser.new_page(viewport={'width':1280,'height':900})
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto(f'http://127.0.0.1:{port}')
            page.get_by_label('Doctor ID',exact=True).fill('browser-doctor')
            page.get_by_label('Password',exact=True).fill('browser-password-123')
            page.get_by_role('button',name='Create doctor ID',exact=True).click()
            page.get_by_role('link',name='New consultation').click()
            page.get_by_label('Patient alias').fill('Synthetic voice patient')
            page.get_by_label('Age',exact=True).fill('42')
            page.get_by_label('Patient record number',exact=True).fill('SYN-BROWSER')
            page.get_by_label('Height (cm)').fill('165')
            page.get_by_label('Weight (kg)').fill('65')
            page.get_by_label('Blood group').select_option('B+')
            # Mock the external microphone service, not the application's handlers.
            page.evaluate('''() => {window.SpeechRecognition=class {start(){this.onstart();this.onresult({resultIndex:0,results:[Object.assign([{transcript:'Synthetic abdominal discomfort for two days.'}],{isFinal:true})]})}stop(){this.onend?.()}}}''')
            page.get_by_role('button',name='Speak consultation',exact=True).click()
            page.get_by_role('button',name='Start speaking',exact=True).click()
            page.get_by_role('button',name='Stop speaking',exact=True).click()
            page.get_by_role('button',name='Close voice consultation').click()
            assert 'Synthetic abdominal discomfort' in page.locator('#note').input_value()
            page.locator('#assessment_note').fill('Synthetic assessment findings.')
            page.get_by_role('button',name='Continue',exact=True).click()
            page.get_by_role('heading',name='Synthetic voice patient').wait_for()
            page.get_by_text('Assessment & medical history',exact=True).click()
            assert 'B+' in page.locator('.fact').filter(has_text='Blood group').inner_text()
            with page.expect_download() as audit:
                page.get_by_role('button',name='Audit record (JSON)',exact=True).click()
            record=json.loads(Path(audit.value.path()).read_text(encoding='utf8'))
            assert record['events'][0]['action']=='Consultation captured'
            with page.expect_download() as info:
                page.get_by_role('button',name='Document',exact=True).click()
            content=Path(info.value.path()).read_text(encoding='utf-8')
            assert 'Height: 165 cm' in content and 'Blood group: B+' in content
            page.get_by_role('button',name='Confirm & check safety',exact=True).click()
            page.get_by_role('heading',name='Safety review',exact=True).wait_for()
            page.get_by_text('Classical references',exact=True).click()
            page.get_by_role('button',name='AyurParam suggestions',exact=True).click()
            page.get_by_text('Verified classical references are not connected yet. Suggestions are unavailable.',exact=True).wait_for()
            page.get_by_label('Notes & next steps').fill('Synthetic review, hold retained.')
            page.get_by_role('button',name='Save decision',exact=True).click()
            page.get_by_text('Saved. Safety holds remain.',exact=True).wait_for()
            page.get_by_role('link',name='Daily activity',exact=True).click()
            page.get_by_label('Patient record number',exact=True).select_option('SYN-BROWSER')
            page.get_by_role('heading',name='Weight (kg)',exact=True).wait_for()
            page.get_by_role('link',name='Connections',exact=True).click()
            page.get_by_role('button',name='Coming later',exact=True).wait_for()
            page.set_viewport_size({'width':375,'height':812})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.get_by_role('link',name='Consultations',exact=True).first.click()
            page.get_by_text('Today',exact=False).wait_for()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.get_by_role('button',name='Sign out',exact=True).click()
            page.get_by_role('heading',name='Welcome back',exact=True).wait_for()
            assert not errors,errors
            browser.close()
        print('Browser checks passed: login, voice transcript, measurements, document, review, charts, connections, mobile, logout.')
    finally:
        server.should_exit=True
        thread.join(timeout=10)
        workspace.ROOT,auth.DATABASE=old_root,old_db
