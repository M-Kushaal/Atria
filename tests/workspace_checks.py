"""Isolated checks: never writes to the practitioner's database."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as workspace
import auth
from fastapi.testclient import TestClient

class WorkspaceChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.old_root,self.old_db=workspace.ROOT,auth.DATABASE
        workspace.ROOT=Path(self.temp.name)
        auth.DATABASE=workspace.ROOT/'atria.sqlite3'
        self.client=TestClient(workspace.app)
        self.credentials={'doctor_id':'doctor-1','password':'test-password-123'}
        self.assertEqual(self.client.post('/api/auth/setup',json=self.credentials).status_code,200)

    def tearDown(self):
        self.client.close()
        workspace.ROOT,auth.DATABASE=self.old_root,self.old_db
        self.temp.cleanup()

    def create(self, **changes):
        data={'alias':'Synthetic patient','age':40,'note':'Synthetic abdominal discomfort for two days.','height_cm':170,'weight_kg':70,'blood_group':'O+','patient_id':'SYN-1','assessment_note':'Synthetic findings',**changes}
        r=self.client.post('/api/cases',json=data)
        self.assertEqual(r.status_code,200,r.text)
        return r.json()

    def test_signin_guard_and_logout(self):
        self.assertEqual(self.client.post('/api/auth/setup',json=self.credentials).status_code,409)
        self.client.post('/api/auth/logout',json={})
        self.assertEqual(self.client.get('/api/cases').status_code,401)
        self.assertEqual(self.client.get('/api/cases/anything').status_code,401)
        self.assertEqual(self.client.post('/api/auth/login',json={**self.credentials,'password':'wrong-password'}).status_code,401)
        self.assertEqual(self.client.post('/api/auth/login',json=self.credentials).status_code,200)
        self.assertEqual(self.client.get('/api/cases').status_code,200)
        self.assertEqual(self.client.post('/api/cases',json={},headers={'origin':'https://example.com'}).status_code,403)

    def test_measurements_and_edit_preserve_order(self):
        first=self.create()
        second=self.create(alias='Second synthetic visit',weight_kg=71)
        self.client.post('/api/cases/'+first['id']+'/update',json={**first['intake'],'weight_kg':69})
        cases=self.client.get('/api/cases').json()
        self.assertEqual([c['id'] for c in cases],[second['id'],first['id']])
        self.assertEqual(cases[1]['intake']['weight_kg'],69)
        self.assertEqual(cases[0]['intake']['blood_group'],'O+')
        self.assertEqual(self.client.post('/api/cases',json={**first['intake'],'height_cm':-1}).status_code,422)
        self.assertEqual(self.client.post('/api/cases',json={**first['intake'],'blood_group':'unknown-value'}).status_code,422)

    def test_other_doctor_record_is_private(self):
        case=self.create()
        with workspace.connection() as db:
            case['doctor_id']='another-doctor'
            db.execute('UPDATE cases SET data=? WHERE id=?',(json.dumps(case),case['id']))
        self.assertEqual(self.client.get('/api/cases').json(),[])
        self.assertEqual(self.client.get('/api/cases/'+case['id']).status_code,404)
        self.assertEqual(self.client.post('/api/cases/'+case['id']+'/analyze',json={}).status_code,404)

    def test_references_gate_and_review_invalidation(self):
        case=self.create()
        url='/api/cases/'+case['id']
        self.assertEqual(self.client.post(url+'/recommendations',json={}).status_code,409)
        self.client.post(url+'/analyze',json={})
        result=self.client.post(url+'/recommendations',json={})
        self.assertEqual(result.status_code,200)
        self.assertFalse(result.json()['available'])
        self.assertEqual(result.json()['suggestions'],[])
        self.client.post(url+'/review',json={'decision':'Reviewed with hold','rationale':'Synthetic review only.'})
        updated=self.client.post(url+'/update',json={**case['intake'],'weight_kg':72}).json()
        self.assertIsNone(updated['analysis'])
        self.assertIsNone(updated['review'])

    def test_reference_ids_must_match_and_success_archives_review(self):
        case=self.create()
        url='/api/cases/'+case['id']
        self.client.post(url+'/analyze',json={})
        self.client.post(url+'/review',json={'decision':'Reviewed with hold','rationale':'Synthetic review only.'})
        source={'id':'synthetic-source-1','state':'verified','reviewer':'Synthetic reviewer','reviewed_on':'2026-11-28','provenance':'https://example.com/synthetic','rights':{'text':'Synthetic fixture'},'sanskrit':'abdominal','work':'Synthetic source','locator':'Synthetic chapter'}
        response=Mock()
        response.json.return_value={'answer':json.dumps({'suggestions':[{'text':'Synthetic assessment point','reference_ids':['invented-id']}]})}
        with patch('evidence.records',return_value=[source]),patch.object(workspace,'config',return_value=('https://example.com','test-key')),patch('httpx.post',return_value=response):
            self.assertEqual(self.client.post(url+'/recommendations',json={}).status_code,503)
            self.assertIsNotNone(self.client.get(url).json()['review'])
            response.json.return_value={'answer':json.dumps({'suggestions':[{'text':'Synthetic assessment point','reference_ids':['synthetic-source-1']}]})}
            result=self.client.post(url+'/recommendations',json={})
            self.assertEqual(result.status_code,200,result.text)
            self.assertEqual(result.json()['suggestions'][0]['references'][0]['id'],'synthetic-source-1')
            self.assertIsNone(self.client.get(url).json()['review'])

if __name__=='__main__': unittest.main()
