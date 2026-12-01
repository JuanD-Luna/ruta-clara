import unittest, tempfile, threading, json, os, urllib.request, urllib.error
from pathlib import Path
import server

class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.saved_env={k:os.environ.get(k) for k in ('DEMO_ADMIN_PASSWORD','DEMO_DRIVER_PASSWORD')}
        os.environ['DEMO_ADMIN_PASSWORD']='Test-Admin-Only-2026!'
        os.environ['DEMO_DRIVER_PASSWORD']='Test-Driver-Only-2026!'
        self.tmp=tempfile.TemporaryDirectory(); self.old_db=server.DB; server.DB=Path(self.tmp.name)/'test.sqlite'; server.init_db()
        self.http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler); self.thread=threading.Thread(target=self.http.serve_forever,daemon=True); self.thread.start(); self.base=f'http://127.0.0.1:{self.http.server_port}'
    def tearDown(self):
        self.http.shutdown(); self.http.server_close(); server.DB=self.old_db; self.tmp.cleanup()
        for k,v in self.saved_env.items():
            if v is None: os.environ.pop(k,None)
            else: os.environ[k]=v
    def req(self,path,method='GET',body=None,cookie=None):
        data=None if body is None else json.dumps(body).encode(); headers={}
        if data is not None: headers['Content-Type']='application/json'
        if cookie: headers['Cookie']=cookie
        q=urllib.request.Request(self.base+path,data=data,headers=headers,method=method)
        try:
            with urllib.request.urlopen(q) as r: return r.status,r.headers, json.loads(r.read())
        except urllib.error.HTTPError as e: return e.code,e.headers,json.loads(e.read())
    def login(self,email,password):
        code,h,d=self.req('/api/login','POST',{'email':email,'password':password}); self.assertEqual(code,200); return h['Set-Cookie'].split(';')[0]
    def test_password_hash_is_not_plaintext(self):
        hashed=server.password_hash('a-secret-password'); self.assertNotEqual(hashed,'a-secret-password'); self.assertTrue(server.password_ok('a-secret-password',hashed)); self.assertFalse(server.password_ok('wrong',hashed))
    def test_admin_to_driver_service_flow_and_isolation(self):
        admin=self.login('admin@demo.local','AdminDemo2026!'); code,_,m=self.req('/api/master',cookie=admin); self.assertEqual(code,200)
        driver_id=m['drivers'][0]['id']; vehicle_id=m['vehicles'][0]['id']; farm_id=m['farms'][0]['id']; plant_id=m['plants'][0]['id']
        payload={'order_no':'T-TEST-01','service_date':'2026-11-11','farm_id':farm_id,'plant_id':plant_id,'driver_id':driver_id,'vehicle_id':vehicle_id,'crates':12,'birds_per_crate':10,'transport_rate':125000}
        code,_,created=self.req('/api/services','POST',payload,admin); self.assertEqual(code,201)
        driver=self.login('conductor@demo.local','DriverDemo2026!'); code,_,items=self.req('/api/services',cookie=driver); self.assertEqual(code,200); self.assertEqual(len(items['services']),1); sid=created['id']
        code,_,updated=self.req(f'/api/services/{sid}','PATCH',{'status':'En curso'},driver); self.assertEqual(code,200)
        code,_,updated=self.req(f'/api/services/{sid}','PATCH',{'status':'Completado'},driver); self.assertEqual(code,200)
        code,_,items=self.req('/api/services',cookie=admin); self.assertEqual(items['services'][0]['status'],'Completado'); self.assertEqual(items['services'][0]['transport_rate'],125000.0)
        with server.connect() as db:
            db.execute("INSERT INTO users(name,email,password,role) VALUES('Otro','otro@demo.local',?,'driver')",(server.password_hash('AnotherDemo2026!'),))
        other=self.login('otro@demo.local','AnotherDemo2026!'); code,_,denied=self.req(f'/api/services/{sid}','PATCH',{'status':'Completado'},other); self.assertEqual(code,403)
    def test_master_data_edit_and_recoverable_deactivation(self):
        admin=self.login('admin@demo.local','AdminDemo2026!')
        code,_,_=self.req('/api/vehicles','POST',{'plate':'ZZZ999','description':'Unidad ficticia'},admin); self.assertEqual(code,201)
        _,_,m=self.req('/api/master',cookie=admin); vehicle=next(x for x in m['vehicles'] if x['plate']=='ZZZ999')
        code,_,_=self.req(f"/api/vehicles/{vehicle['id']}",'PATCH',{'plate':'ZZZ998'},admin); self.assertEqual(code,200)
        code,_,_=self.req(f"/api/vehicles/{vehicle['id']}",'DELETE',cookie=admin); self.assertEqual(code,200)
        _,_,m=self.req('/api/master',cookie=admin); self.assertNotIn('ZZZ998',[x['plate'] for x in m['vehicles']])
    def test_service_requires_positive_crates(self):
        admin=self.login('admin@demo.local','AdminDemo2026!'); _,_,m=self.req('/api/master',cookie=admin)
        code,_,body=self.req('/api/services','POST',{'order_no':'T-INVALID','service_date':'2026-11-11','farm_id':m['farms'][0]['id'],'plant_id':m['plants'][0]['id'],'crates':0},admin)
        self.assertEqual(code,400); self.assertIn('huacales',body['error'].lower())

if __name__=='__main__': unittest.main()

