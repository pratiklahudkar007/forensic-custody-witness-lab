import unittest,copy,csv,io,json
from fastapi.testclient import TestClient
from custody import *
from app import app
class Verification(unittest.TestCase):
    def test_consistent(self):self.assertEqual(check(package(10))['decision'],'CONSISTENT')
    def test_payload(self):self.assertFalse(check(make_case(10,'payload_changed'))['gates']['payload'])
    def test_chain(self):self.assertFalse(check(make_case(10,'event_changed'))['gates']['chain'])
    def test_tail(self):
        r=check(make_case(10,'tail_removed'));self.assertTrue(r['gates']['chain']);self.assertFalse(r['gates']['witness'])
    def test_rewrite(self):
        r=check(make_case(10,'history_rewritten'));self.assertTrue(r['gates']['chain']);self.assertFalse(r['gates']['witness'])
    def test_swap(self):self.assertFalse(check(make_case(10,'checkpoint_swapped'))['gates']['witness'])
    def test_missing(self):self.assertFalse(check(make_case(10,'checkpoint_missing'))['gates']['witness'])
    def test_signed_semantics(self):
        for s in ['signed_time_conflict','signed_holder_conflict']:
            r=check(make_case(10,s));self.assertTrue(r['gates']['witness']);self.assertFalse(r['gates']['custody'])
    def test_invalid_signature(self):
        p=package(10);p['checkpoint']['signature']='00'*64;self.assertFalse(check(p)['gates']['witness'])
    def test_untrusted_key(self):
        p=package(10);p['checkpoint']['signature']=Ed25519PrivateKey.generate().sign(canonical(p['checkpoint']['body'])).hex()
        self.assertFalse(check(p)['gates']['witness'])
    def test_no_mutation(self):
        p=make_case(10,'event_changed');before=copy.deepcopy(p);check(p);self.assertEqual(p,before)
    def test_benchmark(self):
        r=benchmark();self.assertEqual(r['population'],180);self.assertEqual(r['holds'],dict(hold_full=120,hold_hash_only=30,hold_without_witness=60))
        with open('benchmark_results.json') as f:self.assertEqual(json.load(f),r)
class API(unittest.TestCase):
    def setUp(self):self.c=TestClient(app)
    def test_assets(self):
        for url in ['/','/style.css','/ui.js']:self.assertEqual(self.c.get(url).status_code,200)
    def test_queue(self):
        a=self.c.get('/api/cases?decision=HOLD&limit=3').json();self.assertEqual(a['total'],120);self.assertEqual(len(a['rows']),3);self.assertTrue(all(r['decision']=='HOLD' for r in a['rows']))
        b=self.c.get('/api/cases?decision=HOLD&offset=3&limit=3').json();self.assertFalse(set(x['case_id'] for x in a['rows'])&set(x['case_id'] for x in b['rows']))
    def test_detail(self):
        r=self.c.get('/api/cases/E-0001').json();self.assertEqual(r['verification']['case_id'],'E-0001');self.assertIn('payload',r);self.assertNotIn('scenario',r)
        self.assertEqual(self.c.get('/api/cases/not-found').status_code,404)
    def test_invalid(self):
        for q in ['decision=bad','offset=-1','limit=101']:self.assertEqual(self.c.get('/api/cases?'+q).status_code,422)
    def test_export(self):
        r=self.c.get('/api/export?decision=HOLD');rows=list(csv.DictReader(io.StringIO(r.text)));self.assertEqual(len(rows),120);self.assertTrue(all(x['decision']=='HOLD' for x in rows))
    def test_benchmark(self):self.assertEqual(self.c.get('/api/benchmark').json(),benchmark())
if __name__=='__main__':unittest.main()
