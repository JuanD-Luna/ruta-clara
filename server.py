"""Small responsive transport-service platform (Python stdlib + SQLite)."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import hashlib, hmac, json, os, secrets, sqlite3, time, base64
from contextlib import contextmanager

ROOT = Path(__file__).parent
DB = Path(os.environ.get('APP_DB', ROOT / 'data' / 'transport.db'))
SECRET = (os.environ.get('APP_SECRET') or secrets.token_urlsafe(48)).encode()
PORT = int(os.environ.get('PORT', '8000'))
STATUSES = {'Pendiente', 'Asignado', 'En curso', 'Completado', 'Cancelado'}


@contextmanager
def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def password_hash(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 240000)
    return base64.urlsafe_b64encode(salt + key).decode()


def password_ok(password, stored):
    try:
        raw = base64.urlsafe_b64decode(stored.encode())
        return hmac.compare_digest(raw[16:], hashlib.pbkdf2_hmac('sha256', password.encode(), raw[:16], 240000))
    except Exception:
        return False


def init_db():
    with connect() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','driver')), active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS drivers(id INTEGER PRIMARY KEY, user_id INTEGER UNIQUE REFERENCES users(id), name TEXT NOT NULL, phone TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS vehicles(id INTEGER PRIMARY KEY, plate TEXT UNIQUE NOT NULL, description TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS farms(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, location TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS plants(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, location TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS services(id INTEGER PRIMARY KEY, order_no TEXT UNIQUE NOT NULL, remission TEXT DEFAULT '', service_date TEXT NOT NULL, farm_id INTEGER NOT NULL REFERENCES farms(id), plant_id INTEGER NOT NULL REFERENCES plants(id), client TEXT DEFAULT '', transport_rate REAL CHECK(transport_rate IS NULL OR transport_rate >= 0), driver_id INTEGER REFERENCES drivers(id), vehicle_id INTEGER REFERENCES vehicles(id), galpon TEXT DEFAULT '', sex TEXT DEFAULT '', crates INTEGER NOT NULL CHECK(crates > 0), birds_per_crate INTEGER NOT NULL DEFAULT 10 CHECK(birds_per_crate > 0), lock_no TEXT DEFAULT '', shift_at TEXT DEFAULT '', loading_turn TEXT DEFAULT '', slaughter_turn TEXT DEFAULT '', notes TEXT DEFAULT '', status TEXT NOT NULL CHECK(status IN ('Pendiente','Asignado','En curso','Completado','Cancelado')), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE INDEX IF NOT EXISTS idx_services_date ON services(service_date);
        CREATE INDEX IF NOT EXISTS idx_services_driver_status ON services(driver_id,status);
        ''')
        service_columns={r['name'] for r in db.execute('PRAGMA table_info(services)')}
        if 'transport_rate' not in service_columns: db.execute('ALTER TABLE services ADD COLUMN transport_rate REAL')
        if not db.execute('SELECT 1 FROM users LIMIT 1').fetchone():
            admin_email = os.environ.get('DEMO_ADMIN_EMAIL', 'admin@demo.local')
            admin_password = os.environ.get('DEMO_ADMIN_PASSWORD')
            driver_password = os.environ.get('DEMO_DRIVER_PASSWORD')
            if not admin_password or not driver_password:
                raise RuntimeError('Define DEMO_ADMIN_PASSWORD y DEMO_DRIVER_PASSWORD antes de inicializar la base de demostración.')
            db.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)', ('Administración Demo', admin_email, password_hash(admin_password), 'admin'))
            demo = [
                ('Conductor Demo', 'conductor@demo.local', driver_password, 'driver'),
            ]
            for name,email,pw,role in demo:
                cur = db.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)', (name,email,password_hash(pw),role))
                db.execute('INSERT INTO drivers(user_id,name) VALUES(?,?)', (cur.lastrowid,name))
            db.execute("INSERT INTO farms(name,location) VALUES('Granja Ejemplo','Colombia')")
            db.execute("INSERT INTO plants(name,location) VALUES('Planta Ejemplo','Colombia')")
            db.execute("INSERT INTO vehicles(plate,description) VALUES('ABC123','Camión demo')")


def token(user_id, role):
    body = f'{user_id}:{role}:{int(time.time())}'.encode()
    sig = hmac.new(SECRET, body, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(body + b'.' + sig).decode()


def untoken(value):
    try:
        raw = base64.urlsafe_b64decode(value.encode()); body, sig = raw.split(b'.', 1)
        if not hmac.compare_digest(sig, hmac.new(SECRET, body, hashlib.sha256).digest()): return None
        uid, role, issued = body.decode().split(':')
        if time.time() - int(issued) > 43200: return None
        return {'id': int(uid), 'role': role}
    except Exception: return None


def safe(row): return dict(row) if row else None

class Handler(BaseHTTPRequestHandler):
    def send_json(self, value, status=200, headers=None):
        body = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store')
        for k,v in (headers or {}).items(): self.send_header(k,v)
        self.end_headers(); self.wfile.write(body)
    def body(self):
        try: return json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))).decode() or '{}')
        except Exception: raise ValueError('JSON no válido')
    def auth(self):
        c = self.headers.get('Cookie','')
        value = next((part.strip()[7:] for part in c.split(';') if part.strip().startswith('session=')), '')
        u = untoken(value)
        if not u: return None
        with connect() as db:
            row = db.execute('SELECT id,name,email,role,active FROM users WHERE id=?',(u['id'],)).fetchone()
            if not row or not row['active']: return None
            return safe(row)
    def admin(self, user): return bool(user and user['role']=='admin')
    def do_GET(self):
        path=urlparse(self.path).path; user=self.auth()
        if path=='/' or path.startswith('/public/'):
            target=ROOT/'public'/'index.html' if path=='/' else ROOT/path.lstrip('/')
            if not target.resolve().is_relative_to((ROOT/'public').resolve()) or not target.is_file(): return self.send_error(404)
            data=target.read_bytes(); self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8' if target.suffix=='.html' else 'text/javascript; charset=utf-8' if target.suffix=='.js' else 'text/css; charset=utf-8'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data); return
        if path=='/api/me': return self.send_json({'user':user})
        if not user: return self.send_json({'error':'Inicia sesión para continuar'},401)
        with connect() as db:
            if path=='/api/master':
                if not self.admin(user): return self.send_json({'error':'Sin autorización'},403)
                return self.send_json({t:[safe(x) for x in db.execute(f'SELECT * FROM {t} WHERE active=1 ORDER BY name' if t!='vehicles' else 'SELECT * FROM vehicles WHERE active=1 ORDER BY plate')] for t in ('drivers','vehicles','farms','plants')})
            if path=='/api/summary':
                where=' WHERE driver_id=?' if user['role']=='driver' else ''
                params=(db.execute('SELECT id FROM drivers WHERE user_id=?',(user['id'],)).fetchone() or {'id':-1})['id']
                q=lambda sql: db.execute(sql+where, (params,) if where else ()).fetchone()[0]
                return self.send_json({'total':q('SELECT COUNT(*) FROM services'),'pending':q("SELECT COUNT(*) FROM services WHERE status IN ('Pendiente','Asignado')"),'active':q("SELECT COUNT(*) FROM services WHERE status='En curso'"),'completed':q("SELECT COUNT(*) FROM services WHERE status='Completado'"),'recent':[safe(r) for r in db.execute(self.service_query()+where+' ORDER BY s.service_date DESC,s.id DESC LIMIT 5', (params,) if where else ())]})
            if path=='/api/services':
                args=parse_qs(urlparse(self.path).query); filters=[]; vals=[]
                if user['role']=='driver':
                    d=db.execute('SELECT id FROM drivers WHERE user_id=?',(user['id'],)).fetchone(); filters.append('s.driver_id=?'); vals.append(d['id'] if d else -1)
                for key,col in [('status','s.status'),('date','s.service_date'),('driver','s.driver_id'),('farm','s.farm_id')]:
                    if args.get(key): filters.append(f'{col}=?'); vals.append(args[key][0])
                if args.get('q'): filters.append('(s.order_no LIKE ? OR s.remission LIKE ? OR f.name LIKE ? OR p.name LIKE ?)'); vals += [f"%{args['q'][0]}%"]*4
                sql=self.service_query()+(' WHERE '+' AND '.join(filters) if filters else '')+' ORDER BY s.service_date DESC,s.id DESC'
                return self.send_json({'services':[safe(r) for r in db.execute(sql,vals)]})
            if path.startswith('/api/services/'):
                sid=path.rsplit('/',1)[1]; sql=self.service_query()+' WHERE s.id=?'; vals=[sid]
                if user['role']=='driver':
                    d=db.execute('SELECT id FROM drivers WHERE user_id=?',(user['id'],)).fetchone(); sql+=' AND s.driver_id=?'; vals.append(d['id'] if d else -1)
                row=db.execute(sql,vals).fetchone(); return self.send_json({'service':safe(row)} if row else {'error':'Servicio no encontrado'},200 if row else 404)
        return self.send_json({'error':'Ruta no encontrada'},404)
    def service_query(self):
        return '''SELECT s.*,f.name farm,p.name plant,d.name driver,v.plate vehicle FROM services s JOIN farms f ON f.id=s.farm_id JOIN plants p ON p.id=s.plant_id LEFT JOIN drivers d ON d.id=s.driver_id LEFT JOIN vehicles v ON v.id=s.vehicle_id'''
    def do_POST(self):
        path=urlparse(self.path).path
        try: data=self.body()
        except ValueError as e: return self.send_json({'error':str(e)},400)
        user=self.auth()
        if path=='/api/login':
            with connect() as db: row=db.execute('SELECT * FROM users WHERE lower(email)=lower(?) AND active=1',(str(data.get('email','')).strip(),)).fetchone()
            if not row or not password_ok(str(data.get('password','')),row['password']): return self.send_json({'error':'Correo o contraseña incorrectos'},401)
            return self.send_json({'user':{'id':row['id'],'name':row['name'],'role':row['role']}},headers={'Set-Cookie':f"session={token(row['id'],row['role'])}; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200"})
        if path=='/api/logout': return self.send_json({'ok':True},headers={'Set-Cookie':'session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0'})
        if not self.admin(user): return self.send_json({'error':'Solo administración puede crear registros'},403)
        with connect() as db:
            if path=='/api/services':
                required=['order_no','service_date','farm_id','plant_id','crates']
                if any(not str(data.get(k,'')).strip() for k in required): return self.send_json({'error':'Completa número de orden, fecha, granja, planta y huacales'},400)
                try:
                    if int(data['crates']) <= 0 or int(data.get('birds_per_crate') or 10) <= 0: return self.send_json({'error':'Huacales y pollos por huacal deben ser mayores que cero'},400)
                    cur=db.execute('''INSERT INTO services(order_no,remission,service_date,farm_id,plant_id,client,transport_rate,driver_id,vehicle_id,galpon,sex,crates,birds_per_crate,lock_no,shift_at,loading_turn,slaughter_turn,notes,status)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(str(data['order_no']).strip(),data.get('remission',''),data['service_date'],int(data['farm_id']),int(data['plant_id']),data.get('client',''),float(data['transport_rate']) if data.get('transport_rate') not in (None,'') else None,int(data['driver_id']) if data.get('driver_id') else None,int(data['vehicle_id']) if data.get('vehicle_id') else None,data.get('galpon',''),data.get('sex',''),int(data['crates']),int(data.get('birds_per_crate') or 10),data.get('lock_no',''),data.get('shift_at',''),data.get('loading_turn',''),data.get('slaughter_turn',''),data.get('notes',''),'Asignado' if data.get('driver_id') else 'Pendiente'))
                    return self.send_json({'id':cur.lastrowid},201)
                except sqlite3.IntegrityError as e: return self.send_json({'error':'No se pudo guardar: revisa el número de orden y los datos relacionados'},400)
            for table,fields,required in [('farms',['name','location'],['name']),('plants',['name','location'],['name']),('vehicles',['plate','description'],['plate']),('drivers',['name','phone','email','password'],['name','email','password'])]:
                if path==f'/api/{table}':
                    if any(not str(data.get(k,'')).strip() for k in required): return self.send_json({'error':'Faltan campos obligatorios'},400)
                    try:
                        if table=='drivers':
                            cur=db.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',(data['name'],data['email'],password_hash(data['password']),'driver'))
                            db.execute('INSERT INTO drivers(user_id,name,phone) VALUES(?,?,?)',(cur.lastrowid,data['name'],data.get('phone','')))
                        else: db.execute(f'INSERT INTO {table}({",".join(fields)}) VALUES({",".join("?" for _ in fields)})',[data.get(f,'') for f in fields])
                        return self.send_json({'ok':True},201)
                    except sqlite3.IntegrityError: return self.send_json({'error':'El dato ya existe o no es válido'},400)
        return self.send_json({'error':'Ruta no encontrada'},404)
    def do_PATCH(self):
        path=urlparse(self.path).path; user=self.auth()
        if not user: return self.send_json({'error':'Inicia sesión'},401)
        try: data=self.body()
        except ValueError as e: return self.send_json({'error':str(e)},400)
        parts=path.strip('/').split('/')
        tables={'drivers':('drivers',{'name','phone'}),'vehicles':('vehicles',{'plate','description'}),'farms':('farms',{'name','location'}),'plants':('plants',{'name','location'})}
        if len(parts)==3 and parts[0]=='api' and parts[1] in tables:
            if not self.admin(user): return self.send_json({'error':'Sin autorización'},403)
            table,allowed=tables[parts[1]]; row_id=parts[2]
            with connect() as db:
                row=db.execute(f'SELECT * FROM {table} WHERE id=?',(row_id,)).fetchone()
                if not row: return self.send_json({'error':'Registro no encontrado'},404)
                values={k:data[k] for k in allowed if k in data}
                if not values: return self.send_json({'error':'No hay cambios para guardar'},400)
                try:
                    db.execute(f"UPDATE {table} SET {','.join(k+'=?' for k in values)} WHERE id=?",(*values.values(),row_id))
                    if table=='drivers' and 'name' in values and row['user_id']: db.execute('UPDATE users SET name=? WHERE id=?',(values['name'],row['user_id']))
                except sqlite3.IntegrityError: return self.send_json({'error':'El dato ya existe o no es válido'},400)
            return self.send_json({'ok':True})
        if not path.startswith('/api/services/'): return self.send_json({'error':'Ruta no encontrada'},404)
        sid=path.rsplit('/',1)[1]
        with connect() as db:
            row=db.execute('SELECT * FROM services WHERE id=?',(sid,)).fetchone()
            if not row: return self.send_json({'error':'Servicio no encontrado'},404)
            if user['role']=='admin':
                if 'driver_id' in data or 'vehicle_id' in data:
                    db.execute('UPDATE services SET driver_id=?,vehicle_id=?,status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(data.get('driver_id') or None,data.get('vehicle_id') or None,'Asignado' if data.get('driver_id') else 'Pendiente',sid))
            elif user['role']=='driver':
                driver=db.execute('SELECT id FROM drivers WHERE user_id=?',(user['id'],)).fetchone()
                if not driver or row['driver_id']!=driver['id']: return self.send_json({'error':'Este servicio no está asignado a tu usuario'},403)
                new=data.get('status')
                if new not in {'En curso','Completado'} or row['status'] not in {'Asignado','En curso'}: return self.send_json({'error':'Cambio de estado no permitido'},400)
                db.execute('UPDATE services SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(new,sid))
            else: return self.send_json({'error':'Sin autorización'},403)
        return self.send_json({'ok':True})
    def do_DELETE(self):
        path=urlparse(self.path).path; user=self.auth(); parts=path.strip('/').split('/')
        if not self.admin(user): return self.send_json({'error':'Solo administración puede desactivar registros'},403)
        tables={'drivers':'drivers','vehicles':'vehicles','farms':'farms','plants':'plants'}
        if len(parts)!=3 or parts[0]!='api' or parts[1] not in tables: return self.send_json({'error':'Ruta no encontrada'},404)
        table=tables[parts[1]]
        with connect() as db:
            row=db.execute(f'SELECT * FROM {table} WHERE id=?',(parts[2],)).fetchone()
            if not row: return self.send_json({'error':'Registro no encontrado'},404)
            db.execute(f'UPDATE {table} SET active=0 WHERE id=?',(parts[2],))
            if table=='drivers' and row['user_id']: db.execute('UPDATE users SET active=0 WHERE id=?',(row['user_id'],))
        return self.send_json({'ok':True})
    def log_message(self, fmt, *args): print('%s - %s' % (self.log_date_time_string(), fmt % args))

if __name__=='__main__':
    init_db(); print(f'Plataforma local en http://127.0.0.1:{PORT}'); ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
