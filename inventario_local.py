from flask import Flask, request, redirect, url_for, render_template_string, flash, session, send_file
import sqlite3
from datetime import datetime
from pathlib import Path
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from io import BytesIO
import math
from html import escape as h_esc

app = Flask(__name__)
app.secret_key = "cambia-esta-clave-en-produccion"
DB = Path(__file__).with_name("inventario.db")
ROLES = {'admin': 'Administrador', 'editor': 'Editor', 'viewer': 'Solo lectura'}
MAINT_STATUSES = ['Programado','En curso','Realizado','Vencido']
BACKUP_STATUSES = ['OK','Atrasado','Falló']
SERVER_STATUSES = ['Activo','Mantenimiento','Baja']
DEVICE_TYPES = ['Switch','Router','Firewall','Access Point','Servidor','VLAN','Otro']
DEVICE_COLOR = {'Switch':'#2dd4f0','Router':'#5b8def','Firewall':'#ff5d72','Access Point':'#34d399','Servidor':'#ffb454','VLAN':'#a78bfa','Otro':'#8493ad'}
CONNECTION_TYPES = ['Fibra','UTP / Ethernet','WiFi','Enlace virtual','Otro']
TICKET_STATUSES = ['Abierto','En progreso','Esperando repuesto','Resuelto','Cerrado']
TICKET_PROGRESS = {'Abierto':10,'En progreso':45,'Esperando repuesto':60,'Resuelto':90,'Cerrado':100}
TICKET_STATUS_COLOR = {'Abierto':'cyan','En progreso':'amber','Esperando repuesto':'amber','Resuelto':'green','Cerrado':'gray'}
TICKET_PRIORITIES = ['Baja','Media','Alta','Urgente']
TICKET_PRIORITY_COLOR = {'Baja':'cyan','Media':'amber','Alta':'red','Urgente':'red'}
TICKET_CATEGORIES = ['Hardware','Software','Redes','Accesos y usuarios','Otro']

# Aplicación local empresarial: multiempresa, inventario aislado, auditoría y panel ejecutivo.
BASE = r'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{title}} | Core IT</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');
:root{
  --bg:#0a0f1c;--bg-elevated:#0f1728;--surface:#131c30;--surface-2:#18233b;
  --border:#223049;--border-soft:#1a2438;
  --text:#eaf0fb;--text-dim:#a7b4cc;--muted:#6f7f9c;
  --cyan:#2dd4f0;--cyan-dim:#0ea5c4;
  --blue:#5b8def;--green:#34d399;--red:#ff5d72;--amber:#ffb454;
  --font-display:'Space Grotesk','Segoe UI',system-ui,sans-serif;
  --font-body:'Inter','Segoe UI',system-ui,sans-serif;
  --font-mono:'JetBrains Mono',ui-monospace,'Cascadia Code',monospace;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:14px var(--font-body);
  background-image:radial-gradient(circle at 12% 8%,rgba(45,212,240,.06),transparent 42%),radial-gradient(circle at 88% 92%,rgba(91,141,239,.05),transparent 45%);
  background-attachment:fixed}
.layout{display:flex;min-height:100vh}
.side{width:245px;background:var(--bg-elevated);border-right:1px solid var(--border-soft);color:var(--text-dim);padding:22px 14px;flex-shrink:0;position:relative}
.side::before{content:'';position:absolute;top:0;left:0;right:0;height:180px;background:radial-gradient(circle at 30% 0%,rgba(45,212,240,.10),transparent 70%);pointer-events:none}
.logo{font-family:var(--font-display);font-size:19px;font-weight:700;color:#fff;padding:8px 12px 30px;position:relative}
.logo img{filter:drop-shadow(0 0 14px rgba(45,212,240,.22))}
.logo small{display:block;font-family:var(--font-body);font-size:11px;color:var(--muted);font-weight:400;margin-top:7px}
.side a{display:flex;align-items:center;gap:9px;color:var(--text-dim);text-decoration:none;padding:11px 14px;border-radius:9px;margin:2px 0;font-size:13.5px;font-weight:500;position:relative;transition:background .15s,color .15s}
.side a:hover{background:var(--surface-2);color:var(--text)}
.side a.active{background:var(--surface-2);color:var(--cyan)}
.side a.active::before{content:'';position:absolute;left:-14px;top:8px;bottom:8px;width:3px;border-radius:0 3px 3px 0;background:var(--cyan);box-shadow:0 0 10px rgba(45,212,240,.6)}
.side .section{font-family:var(--font-display);font-size:10px;text-transform:uppercase;letter-spacing:1.6px;color:var(--muted);padding:20px 14px 6px;font-weight:600}
.main{flex:1;min-width:0}
.top{height:68px;background:var(--bg-elevated);border-bottom:1px solid var(--border-soft);display:flex;align-items:center;justify-content:space-between;padding:0 30px}
.company{font-weight:600;font-size:13.5px;color:var(--text-dim)}
.company select{margin-left:10px;border:1px solid var(--border);border-radius:8px;padding:8px 12px;background:var(--surface);color:var(--text);font:inherit}
.status{color:var(--muted);font-size:12.5px;display:flex;align-items:center;gap:7px;font-family:var(--font-mono)}
.dot{width:7px;height:7px;border-radius:50%;background:var(--green);box-shadow:0 0 8px rgba(52,211,153,.8)}
@media(prefers-reduced-motion:no-preference){.dot{animation:pulse 2.4s ease-in-out infinite}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
.wrap{max-width:1500px;margin:auto;padding:30px}
.eyebrow{color:var(--cyan);font-family:var(--font-display);font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:1.6px}
h1{font-family:var(--font-display);margin:6px 0 5px;font-size:28px;font-weight:700;color:#fff;letter-spacing:-.2px}
h2{font-family:var(--font-display);font-size:16.5px;margin:0 0 16px;font-weight:600;color:var(--text)}
.sub{color:var(--muted);margin:0 0 25px;font-size:13.5px}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:17px}
.grid .card{position:relative;overflow:hidden}
.grid .card::before{content:'';position:absolute;top:0;left:0;right:0;height:3px}
.grid .card:nth-child(1)::before{background:linear-gradient(90deg,var(--cyan),transparent)}
.grid .card:nth-child(2)::before{background:linear-gradient(90deg,var(--green),transparent)}
.grid .card:nth-child(3)::before{background:linear-gradient(90deg,var(--amber),transparent)}
.grid .card:nth-child(4)::before{background:linear-gradient(90deg,var(--red),transparent)}
.card{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:20px;box-shadow:0 8px 24px rgba(0,0,0,.25)}
.metric{font-family:var(--font-mono);font-size:30px;font-weight:600;margin-top:12px}
.metric.blue{color:var(--cyan)}.metric.red{color:var(--red)}.metric.green{color:var(--green)}.metric.amber{color:var(--amber)}
.label{font-size:11.5px;color:var(--muted);font-weight:600;letter-spacing:.4px;text-transform:uppercase}
.toolbar{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;margin:25px 0 15px}
.actions{display:flex;gap:8px;flex-wrap:wrap}
.btn{display:inline-block;border:0;border-radius:8px;background:linear-gradient(135deg,var(--cyan),var(--cyan-dim));color:#04222b;text-decoration:none;padding:10px 14px;cursor:pointer;font-weight:700;font-family:var(--font-body)}
.btn:hover{filter:brightness(1.08)}
.btn.gray{background:var(--surface-2);color:var(--text-dim);border:1px solid var(--border)}
.btn.red{background:var(--red);color:#2b0308}
.btn.green{background:var(--green);color:#04261a}
.btn.light{background:rgba(45,212,240,.1);color:var(--cyan);border:1px solid rgba(45,212,240,.3)}
.btn.small{padding:6px 11px;font-size:12px}
.cat-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}
.cat-card{display:block;background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:18px;text-decoration:none;color:var(--text);transition:border-color .15s,transform .15s}
.cat-card:hover{border-color:var(--cyan);transform:translateY(-2px)}
.cat-card-top{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;margin-bottom:16px}
.cat-name{font-family:var(--font-display);font-weight:600;font-size:15px}
.cat-stats{display:flex;gap:24px}
.cat-stats div{display:flex;flex-direction:column;gap:2px}
.cat-stats b{font-family:var(--font-mono);font-size:21px;color:var(--cyan)}
.cat-stats span{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:.4px}
table{width:100%;border-collapse:collapse;background:var(--surface);border:1px solid var(--border);border-radius:12px;overflow:hidden}
th,td{padding:13px 14px;border-bottom:1px solid var(--border-soft);text-align:left}
th{font-family:var(--font-display);font-size:10.5px;text-transform:uppercase;letter-spacing:.6px;color:var(--muted);background:var(--bg-elevated);font-weight:600}
tr:last-child td{border-bottom:0}
tr:hover td{background:var(--surface-2)}
.pill{padding:4px 9px;border-radius:99px;background:rgba(45,212,240,.1);color:var(--cyan);border:1px solid rgba(45,212,240,.3);font-size:11px;font-weight:600;font-family:var(--font-mono)}
.pill.red{background:rgba(255,93,114,.1);color:var(--red);border-color:rgba(255,93,114,.3)}
.pill.green{background:rgba(52,211,153,.1);color:var(--green);border-color:rgba(52,211,153,.3)}
.pill.amber{background:rgba(255,180,84,.1);color:var(--amber);border-color:rgba(255,180,84,.3)}
.pill.gray{background:rgba(132,147,173,.12);color:var(--gray,#8493ad);border-color:rgba(132,147,173,.3)}
a.rowlink{color:inherit;text-decoration:none;display:block}
.board{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;align-items:start}
.board-col{background:var(--bg-elevated);border:1px solid var(--border-soft);border-radius:12px;padding:12px}
.board-col h3{font-family:var(--font-display);font-size:12px;text-transform:uppercase;letter-spacing:.5px;color:var(--text-dim);margin:2px 4px 12px;display:flex;justify-content:space-between}
.board-col h3 span{font-family:var(--font-mono);color:var(--muted)}
.ticket-card{display:block;background:var(--surface);border:1px solid var(--border);border-radius:11px;padding:13px;margin-bottom:10px;text-decoration:none;color:var(--text)}
.ticket-card:hover{border-color:var(--cyan)}
.ticket-card .tid{font-family:var(--font-mono);color:var(--muted);font-size:10.5px}
.ticket-card .ttitle{font-weight:600;font-size:13px;margin:4px 0 8px;line-height:1.3}
.ticket-card .tmeta{display:flex;justify-content:space-between;align-items:center;font-size:11px;color:var(--muted)}
.progress{height:6px;background:var(--border-soft);border-radius:9px;overflow:hidden;margin-top:8px}
.progress i{display:block;height:100%;border-radius:9px}
.timeline .entry{display:flex;gap:12px;padding:12px 0;border-bottom:1px solid var(--border-soft)}
.timeline .entry:last-child{border-bottom:0}
.timeline .tdot{width:9px;height:9px;border-radius:50%;background:var(--cyan);margin-top:5px;flex-shrink:0;box-shadow:0 0 8px rgba(45,212,240,.5)}
.timeline .tmeta{color:var(--muted);font-size:11.5px;font-family:var(--font-mono);margin-top:2px}
.kb-card{display:block;background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:18px;text-decoration:none;color:var(--text)}
.kb-card:hover{border-color:var(--cyan)}
.kb-card p{color:var(--muted);font-size:12.5px;margin:8px 0 0;line-height:1.5}
.legend{display:flex;flex-wrap:wrap;gap:16px;margin-top:14px}
.legend-item{display:flex;align-items:center;gap:7px;font-size:12px;color:var(--text-dim)}
.legend-item i{width:11px;height:11px;border-radius:50%;display:inline-block}
@media(max-width:1100px){.board{grid-template-columns:repeat(2,1fr)}}
@media(max-width:650px){.board{grid-template-columns:1fr}}
.muted{color:var(--muted);font-size:12px}
.mono{font-family:var(--font-mono)}
.formgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:15px}
label{font-size:12px;font-weight:600;color:var(--text-dim)}
input,select,textarea{display:block;width:100%;margin:7px 0 12px;padding:11px;border:1px solid var(--border);border-radius:8px;background:var(--bg-elevated);color:var(--text);font:inherit}
input:focus,select:focus,textarea:focus{outline:0;border-color:var(--cyan);box-shadow:0 0 0 3px rgba(45,212,240,.12)}
input:disabled{opacity:.6}
textarea{min-height:80px}
.filter{display:grid;grid-template-columns:2fr 1fr auto;gap:10px;align-items:end}
.alert{padding:13px 16px;border-radius:9px;background:rgba(45,212,240,.08);color:var(--cyan);border-left:3px solid var(--cyan);margin-bottom:18px}
.empty{text-align:center;color:var(--muted);padding:35px}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:17px}
.bar{height:8px;background:var(--border-soft);border-radius:9px;overflow:hidden}
.bar i{display:block;height:100%;background:linear-gradient(90deg,var(--cyan),var(--blue));border-radius:9px}
.modal-link{float:right}
.nav-toggle-cb{display:none}
.nav-toggle-btn{display:none;align-items:center;gap:8px;color:var(--text);background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:9px 12px;font-weight:600;font-size:13px;cursor:pointer}
.nav-backdrop{display:none}
@media(max-width:950px){.grid{grid-template-columns:repeat(2,1fr)}.side{width:205px}.charts{grid-template-columns:1fr}}
@media(max-width:650px){
.nav-toggle-btn{display:inline-flex;order:1}
.top{flex-wrap:wrap;height:auto;padding:12px 16px;row-gap:10px}
.company{flex-basis:100%;order:2}
.company select{width:100%}
.status{order:3;flex-basis:100%}
.side{position:fixed;top:0;left:0;bottom:0;z-index:60;width:78vw;max-width:290px;transform:translateX(-105%);transition:transform .25s ease;overflow-y:auto;box-shadow:0 0 50px rgba(0,0,0,.6)}
.nav-toggle-cb:checked ~ .side{transform:translateX(0)}
.nav-backdrop{display:none;position:fixed;inset:0;background:rgba(4,8,16,.6);z-index:55}
.nav-toggle-cb:checked ~ .nav-backdrop{display:block}
.side .section{display:block}
.wrap{padding:16px 12px}
.grid,.formgrid{grid-template-columns:1fr}
.filter{grid-template-columns:1fr}
h1{font-size:22px}
.toolbar{margin:20px 0 12px}
table{border:none;background:transparent;border-radius:0}
table thead{display:none}
table tr{display:block;background:var(--surface);border:1px solid var(--border);border-radius:12px;margin-bottom:10px;overflow:hidden}
table td{display:block;padding:10px 13px;border-bottom:1px solid var(--border-soft);text-align:left}
table td:last-child{border-bottom:0}
table td::before{content:attr(data-label);display:block;font-family:var(--font-display);font-size:9.5px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted);margin-bottom:4px}
table td.empty{text-align:center}
table td.empty::before{content:none}
table td.actions-cell{display:flex;flex-wrap:wrap;gap:8px}
table td.actions-cell::before{content:none;flex-basis:100%}
}
</style></head><body><div class="layout">
<input type="checkbox" id="navToggle" class="nav-toggle-cb">
<aside class="side"><div class="logo"><img src="{{url_for('static',filename='core-it.png')}}" alt="Core IT" style="max-width:150px;display:block"><small>Gestión empresarial de activos</small></div><div class="section">Operación</div><a href="{{url_for('dashboard')}}" class="{{'active' if request.path=='/' else ''}}">▦ Panel ejecutivo</a><a href="{{url_for('inventory')}}" class="{{'active' if request.path.startswith('/inventory') else ''}}">▤ Inventario</a><a href="{{url_for('movement')}}" class="{{'active' if request.path.startswith('/movement') else ''}}">⇄ Movimientos</a><a href="{{url_for('tickets')}}" class="{{'active' if request.path.startswith('/tickets') else ''}}">☎ Mesa de ayuda</a><a href="{{url_for('maintenance')}}" class="{{'active' if request.path.startswith('/maintenance') else ''}}">⚙ Mantenimiento</a><a href="{{url_for('history')}}" class="{{'active' if request.path.startswith('/history') else ''}}">◷ Auditoría</a><div class="section">Gestión IT</div><a href="{{url_for('suppliers')}}" class="{{'active' if request.path.startswith('/suppliers') else ''}}">✦ Garantías y proveedores</a><a href="{{url_for('licenses')}}" class="{{'active' if request.path.startswith('/licenses') else ''}}">▥ Licencias y software</a><a href="{{url_for('servers')}}" class="{{'active' if request.path.startswith('/servers') else ''}}">▧ Servidores</a><a href="{{url_for('backups')}}" class="{{'active' if request.path.startswith('/backups') else ''}}">⟲ Backups</a><a href="{{url_for('netdocs')}}" class="{{'active' if request.path.startswith('/netdocs') else ''}}">◈ Documentación técnica</a><a href="{{url_for('kb')}}" class="{{'active' if request.path.startswith('/kb') else ''}}">◉ Base de conocimiento</a><div class="section">Reportes</div><a href="{{url_for('reports')}}" class="{{'active' if request.path.startswith('/reports') else ''}}">◫ Panel gerencial</a><div class="section">Configuración</div><a href="{{url_for('companies')}}" class="{{'active' if request.path.startswith('/companies') else ''}}">▣ Empresas</a><a href="{{url_for('categories')}}" class="{{'active' if request.path.startswith('/categories') else ''}}">◫ Categorías</a>{% if session.get('user_id') and current_user() and current_user()['role']=='admin' %}<a href="{{url_for('users')}}" class="{{'active' if request.path.startswith('/users') else ''}}">♙ Usuarios y permisos</a><a href="{{url_for('security')}}" class="{{'active' if request.path.startswith('/security') else ''}}">⛨ Seguridad</a>{% endif %}<a href="{{url_for('logout')}}">⇥ Cerrar sesión</a></aside>
<label for="navToggle" class="nav-backdrop"></label>
<section class="main"><header class="top"><label for="navToggle" class="nav-toggle-btn">☰ Menú</label><div class="company">Empresa activa: {% if active_company %}<form style="display:inline" method="post" action="{{url_for('select_company')}}"><select name="company_id" onchange="this.form.submit()">{% for c in companies %}<option value="{{c.id}}" {% if c.id==active_company.id %}selected{% endif %}>{{c.name}}</option>{% endfor %}</select></form>{% else %}<span class="muted">sin configurar</span>{% endif %}</div><div class="status"><span class="dot"></span>Sistema local · {{today}}</div></header><main class="wrap">{% with messages=get_flashed_messages() %}{% for m in messages %}<div class="alert">{{m}}</div>{% endfor %}{% endwith %}{{body|safe}}</main></section></div></body></html>'''

def db():
    c=sqlite3.connect(DB, timeout=15)
    c.row_factory=sqlite3.Row
    c.execute('PRAGMA busy_timeout=15000')
    c.execute('PRAGMA journal_mode=WAL')
    c.execute('PRAGMA foreign_keys=ON')
    return c

def now(): return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def current_user():
    uid=session.get('user_id')
    if not uid: return None
    c=db(); user=c.execute('SELECT * FROM users WHERE id=? AND active=1',(uid,)).fetchone(); c.close()
    return user

app.jinja_env.globals['current_user'] = current_user

def login_required(view):
    @wraps(view)
    def wrapped(*args,**kwargs):
        if not current_user(): return redirect(url_for('login', next=request.path))
        return view(*args,**kwargs)
    return wrapped

def roles_required(*allowed):
    def decorator(view):
        @wraps(view)
        def wrapped(*args,**kwargs):
            user=current_user()
            if not user: return redirect(url_for('login', next=request.path))
            if user['role'] not in allowed:
                flash('No tienes permisos para realizar esta acción.')
                return redirect(request.referrer or url_for('dashboard'))
            return view(*args,**kwargs)
        return wrapped
    return decorator

def init_db():
    c=db(); c.executescript('''PRAGMA foreign_keys=ON;
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,username TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'viewer',active INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS companies(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL,description TEXT,created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL);
    CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY,company_id INTEGER NOT NULL,category_id INTEGER,name TEXT NOT NULL,brand TEXT,model TEXT,serial TEXT,quantity INTEGER NOT NULL DEFAULT 0,min_quantity INTEGER NOT NULL DEFAULT 0,status TEXT DEFAULT 'Disponible',notes TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE SET NULL);
    CREATE TABLE IF NOT EXISTS movements(id INTEGER PRIMARY KEY,item_id INTEGER NOT NULL,type TEXT NOT NULL,amount INTEGER NOT NULL,before_qty INTEGER NOT NULL,after_qty INTEGER NOT NULL,reason TEXT NOT NULL,person TEXT,created_at TEXT NOT NULL,FOREIGN KEY(item_id) REFERENCES items(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY,company_id INTEGER,item_name TEXT,action TEXT NOT NULL,details TEXT,username TEXT,created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS suppliers(id INTEGER PRIMARY KEY,company_id INTEGER NOT NULL,name TEXT NOT NULL,contact_name TEXT,phone TEXT,email TEXT,notes TEXT,created_at TEXT NOT NULL,FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS maintenance(id INTEGER PRIMARY KEY,company_id INTEGER NOT NULL,item_id INTEGER,title TEXT NOT NULL,type TEXT,frequency_days INTEGER,last_done TEXT,next_due TEXT,assignee TEXT,status TEXT NOT NULL DEFAULT 'Programado',notes TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,FOREIGN KEY(item_id) REFERENCES items(id) ON DELETE SET NULL);
    CREATE TABLE IF NOT EXISTS licenses(id INTEGER PRIMARY KEY,company_id INTEGER NOT NULL,name TEXT NOT NULL,vendor TEXT,license_type TEXT,seats_total INTEGER DEFAULT 1,seats_used INTEGER DEFAULT 0,purchase_date TEXT,expiry_date TEXT,cost TEXT,notes TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS servers(id INTEGER PRIMARY KEY,company_id INTEGER NOT NULL,name TEXT NOT NULL,ip TEXT,os TEXT,role TEXT,cpu TEXT,ram TEXT,disk TEXT,location TEXT,status TEXT NOT NULL DEFAULT 'Activo',notes TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS backups(id INTEGER PRIMARY KEY,company_id INTEGER NOT NULL,name TEXT NOT NULL,backup_type TEXT,frequency TEXT,last_success TEXT,next_scheduled TEXT,location TEXT,responsible TEXT,status TEXT NOT NULL DEFAULT 'OK',notes TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS netdocs(id INTEGER PRIMARY KEY,company_id INTEGER NOT NULL,name TEXT NOT NULL,device_type TEXT,ip_address TEXT,vlan TEXT,location TEXT,notes TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS netdoc_links(id INTEGER PRIMARY KEY,company_id INTEGER NOT NULL,from_id INTEGER NOT NULL,to_id INTEGER NOT NULL,label TEXT,created_at TEXT NOT NULL,FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,FOREIGN KEY(from_id) REFERENCES netdocs(id) ON DELETE CASCADE,FOREIGN KEY(to_id) REFERENCES netdocs(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS kb_articles(id INTEGER PRIMARY KEY,company_id INTEGER NOT NULL,title TEXT NOT NULL,category TEXT,content TEXT,author TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY,company_id INTEGER NOT NULL,title TEXT NOT NULL,description TEXT,category TEXT,priority TEXT NOT NULL DEFAULT 'Media',status TEXT NOT NULL DEFAULT 'Abierto',requester TEXT,assignee TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS ticket_updates(id INTEGER PRIMARY KEY,ticket_id INTEGER NOT NULL,note TEXT,status_to TEXT,author TEXT,created_at TEXT NOT NULL,FOREIGN KEY(ticket_id) REFERENCES tickets(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS login_audit(id INTEGER PRIMARY KEY,username TEXT,success INTEGER NOT NULL,ip TEXT,created_at TEXT NOT NULL);'''); c.commit()
    cols=[r[1] for r in c.execute("PRAGMA table_info(movements)").fetchall()]
    if 'username' not in cols:
        c.execute('ALTER TABLE movements ADD COLUMN username TEXT'); c.commit()
    if 'before_qty' not in cols:
        c.execute('ALTER TABLE movements ADD COLUMN before_qty INTEGER NOT NULL DEFAULT 0'); c.commit()
    if 'after_qty' not in cols:
        c.execute('ALTER TABLE movements ADD COLUMN after_qty INTEGER NOT NULL DEFAULT 0'); c.commit()
    if 'reason' not in cols:
        c.execute("ALTER TABLE movements ADD COLUMN reason TEXT NOT NULL DEFAULT ''"); c.commit()
    if 'person' not in cols:
        c.execute('ALTER TABLE movements ADD COLUMN person TEXT'); c.commit()
    if 'amount' not in cols:
        c.execute('ALTER TABLE movements ADD COLUMN amount INTEGER NOT NULL DEFAULT 0'); c.commit()
    if 'type' not in cols:
        c.execute("ALTER TABLE movements ADD COLUMN type TEXT NOT NULL DEFAULT 'Ajuste'"); c.commit()
    icols=[r[1] for r in c.execute("PRAGMA table_info(items)").fetchall()]
    if 'location' not in icols:
        c.execute('ALTER TABLE items ADD COLUMN location TEXT'); c.commit()
    if 'supplier_id' not in icols:
        c.execute('ALTER TABLE items ADD COLUMN supplier_id INTEGER'); c.commit()
    if 'warranty_expiry' not in icols:
        c.execute('ALTER TABLE items ADD COLUMN warranty_expiry TEXT'); c.commit()
    if 'purchase_date' not in icols:
        c.execute('ALTER TABLE items ADD COLUMN purchase_date TEXT'); c.commit()
    ucols=[r[1] for r in c.execute("PRAGMA table_info(users)").fetchall()]
    if 'last_login' not in ucols:
        c.execute('ALTER TABLE users ADD COLUMN last_login TEXT'); c.commit()
    if 'last_login_ip' not in ucols:
        c.execute('ALTER TABLE users ADD COLUMN last_login_ip TEXT'); c.commit()
    acols=[r[1] for r in c.execute("PRAGMA table_info(audit_log)").fetchall()]
    if 'username' not in acols:
        c.execute('ALTER TABLE audit_log ADD COLUMN username TEXT'); c.commit()
    if 'details' not in acols:
        c.execute('ALTER TABLE audit_log ADD COLUMN details TEXT'); c.commit()
    if not c.execute('SELECT 1 FROM users LIMIT 1').fetchone():
        c.execute('INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)',('admin',generate_password_hash('admin123'),'admin',now()))
        c.commit()
    c.close()

def log_audit(c,company_id,item_name,action,details,username):
    c.execute('INSERT INTO audit_log(company_id,item_name,action,details,username,created_at) VALUES(?,?,?,?,?,?)',(company_id,item_name,action,details,username,now()))

def count_active_admins(c,exclude_id=None):
    q='SELECT COUNT(*) FROM users WHERE role=\'admin\' AND active=1'; args=[]
    if exclude_id is not None: q+=' AND id<>?'; args.append(exclude_id)
    return c.execute(q,args).fetchone()[0]

def compute_layout(node_ids,edges,width=900,height=560,iterations=250):
    n=len(node_ids)
    if n==0: return {}
    pos={}
    r=min(width,height)/2.6
    for i,nid in enumerate(node_ids):
        ang=2*math.pi*i/n
        pos[nid]=[width/2+r*math.cos(ang),height/2+r*math.sin(ang)]
    if n==1: return pos
    k=math.sqrt((width*height)/n)*0.9
    for it in range(iterations):
        disp={nid:[0.0,0.0] for nid in node_ids}
        for i in range(n):
            for j in range(i+1,n):
                a,b=node_ids[i],node_ids[j]
                dx=pos[a][0]-pos[b][0]; dy=pos[a][1]-pos[b][1]
                dist=math.hypot(dx,dy) or 0.01
                force=(k*k)/dist
                ux,uy=dx/dist,dy/dist
                disp[a][0]+=ux*force; disp[a][1]+=uy*force
                disp[b][0]-=ux*force; disp[b][1]-=uy*force
        for a,b in edges:
            if a not in pos or b not in pos: continue
            dx=pos[a][0]-pos[b][0]; dy=pos[a][1]-pos[b][1]
            dist=math.hypot(dx,dy) or 0.01
            force=(dist*dist)/k
            ux,uy=dx/dist,dy/dist
            disp[a][0]-=ux*force; disp[a][1]-=uy*force
            disp[b][0]+=ux*force; disp[b][1]+=uy*force
        temp=max(width,height)*(1-it/iterations)*0.08
        for nid in node_ids:
            dx,dy=disp[nid]
            dist=math.hypot(dx,dy) or 0.01
            step=min(dist,temp)
            pos[nid][0]=min(width-75,max(75,pos[nid][0]+dx/dist*step))
            pos[nid][1]=min(height-75,max(75,pos[nid][1]+dy/dist*step))
    return pos

def render_topology_svg(devices,links,pos,width=900,height=560):
    parts=[f'<svg viewBox="0 0 {width} {height}" width="100%" style="min-height:380px;display:block" xmlns="http://www.w3.org/2000/svg">']
    for l in links:
        a,b=l['from_id'],l['to_id']
        if a not in pos or b not in pos: continue
        x1,y1=pos[a]; x2,y2=pos[b]
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#2a3a56" stroke-width="1.6"/>')
        if l['label']:
            mx,my=(x1+x2)/2,(y1+y2)/2; lbl=h_esc(l['label'])
            lw=max(40,len(l['label'])*6.2)
            parts.append(f'<rect x="{mx-lw/2:.1f}" y="{my-9:.1f}" width="{lw:.1f}" height="16" rx="4" fill="#0f1728" stroke="#223049"/><text x="{mx:.1f}" y="{my+3.5:.1f}" font-size="9" fill="#8493ad" text-anchor="middle" font-family="JetBrains Mono,monospace">{lbl}</text>')
    for d in devices:
        if d['id'] not in pos: continue
        x,y=pos[d['id']]; color=DEVICE_COLOR.get(d['device_type'] or 'Otro','#8493ad')
        name=h_esc(d['name']); ip=h_esc(d['ip_address'] or ''); dtype=d['device_type'] or 'Otro'
        tip=h_esc(f"{d['name']} ({dtype}) · IP: {d['ip_address'] or 's/d'} · VLAN: {d['vlan'] or 's/d'} · {d['location'] or 'sin ubicación'}")
        initial=h_esc(dtype[0])
        parts.append(f'<g><circle cx="{x:.1f}" cy="{y:.1f}" r="24" fill="{color}22" stroke="{color}" stroke-width="2"/><text x="{x:.1f}" y="{y+5:.1f}" font-size="15" text-anchor="middle" fill="{color}" font-family="Space Grotesk,sans-serif" font-weight="700">{initial}</text><text x="{x:.1f}" y="{y+40:.1f}" font-size="11" text-anchor="middle" fill="#eaf0fb" font-family="Inter,sans-serif" font-weight="600">{name}</text>')
        if ip: parts.append(f'<text x="{x:.1f}" y="{y+53:.1f}" font-size="9.5" text-anchor="middle" fill="#6f7f9c" font-family="JetBrains Mono,monospace">{ip}</text>')
        parts.append(f'<title>{tip}</title></g>')
    parts.append('</svg>')
    return ''.join(parts)

def context(c=None):
    own=c is None; c=c or db(); cs=c.execute('SELECT * FROM companies ORDER BY name').fetchall(); wanted=session.get('company_id'); active=next((x for x in cs if x['id']==wanted),cs[0] if cs else None)
    if active: session['company_id']=active['id']
    if own: c.close()
    return cs,active

def page(title,body,**ctx):
    cs,active=context(); ctx.update(companies=cs,active_company=active,today=datetime.now().strftime('%d/%m/%Y %H:%M')); return render_template_string(BASE,title=title,body=render_template_string(body,**ctx),**ctx)

def require_company():
    _,a=context(); return a

LOGIN_PAGE = r'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ingresar | Core IT</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@600;700&family=Inter:wght@400;500;600;700&display=swap');
*{box-sizing:border-box}
body{margin:0;min-height:100vh;font:14px 'Inter','Segoe UI',Arial,sans-serif;display:flex;align-items:center;justify-content:center;background:url("{{url_for('static',filename='fondo_it.jpg')}}") center/cover no-repeat #0a0f1c}
.login-box{width:100%;max-width:380px;background:#0f1728ee;backdrop-filter:blur(8px);border:1px solid #2dd4f02b;border-radius:16px;padding:36px 32px;box-shadow:0 25px 70px #00000080,0 0 40px #2dd4f012}
.login-box img{display:block;max-width:210px;margin:0 auto 8px;filter:drop-shadow(0 0 16px rgba(45,212,240,.25))}
.tagline{text-align:center;color:#6f7f9c;font-size:12px;margin:0 0 28px;letter-spacing:.3px}
label{font-size:12px;font-weight:600;color:#a7b4cc;display:block;margin-bottom:6px}
input{display:block;width:100%;margin:0 0 16px;padding:12px 13px;border:1px solid #22304966;border-radius:9px;background:#ffffff08;color:#eaf0fb;font:inherit}
input::placeholder{color:#5c6c8a}
input:focus{outline:0;border-color:#2dd4f0;background:#ffffff0f;box-shadow:0 0 0 3px rgba(45,212,240,.12)}
button{width:100%;border:0;border-radius:9px;background:linear-gradient(135deg,#2dd4f0,#0ea5c4);color:#04222b;padding:13px;font-weight:700;font-size:14px;cursor:pointer;margin-top:6px;font-family:'Inter',sans-serif}
button:hover{filter:brightness(1.08)}
.alert{padding:11px 14px;border-radius:9px;background:#ff5d7216;color:#ff8b9a;border-left:3px solid #ff5d72;margin-bottom:18px;font-size:13px}
</style></head><body>
<div class="login-box">
<img src="{{url_for('static',filename='core-it.png')}}" alt="Core IT">
<p class="tagline">Gestión empresarial de activos</p>
{% with messages=get_flashed_messages() %}{% for m in messages %}<div class="alert">{{m}}</div>{% endfor %}{% endwith %}
<form method="post">
<label>Usuario</label><input name="username" placeholder="Usuario" required autofocus>
<label>Contraseña</label><input type="password" name="password" placeholder="Contraseña" required>
<button>Ingresar</button>
</form>
</div>
</body></html>'''

@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        uname=request.form.get('username','').strip(); ip=request.headers.get('X-Forwarded-For',request.remote_addr or '')
        c=db(); user=c.execute('SELECT * FROM users WHERE username=? COLLATE NOCASE AND active=1',(uname,)).fetchone()
        if user and check_password_hash(user['password_hash'],request.form.get('password','')):
            t=now()
            c.execute('INSERT INTO login_audit(username,success,ip,created_at) VALUES(?,?,?,?)',(user['username'],1,ip,t))
            c.execute('UPDATE users SET last_login=?,last_login_ip=? WHERE id=?',(t,ip,user['id']))
            c.commit(); c.close()
            session['user_id']=user['id']; return redirect(request.args.get('next') or url_for('dashboard'))
        c.execute('INSERT INTO login_audit(username,success,ip,created_at) VALUES(?,?,?,?)',(uname,0,ip,now()))
        c.commit(); c.close()
        flash('Usuario o contraseña incorrectos.')
    return render_template_string(LOGIN_PAGE)

@app.get('/logout')
def logout(): session.clear(); return redirect(url_for('login'))

@app.post('/select-company')
@login_required
def select_company(): session['company_id']=int(request.form['company_id']); return redirect(request.referrer or url_for('dashboard'))

@app.route('/')
@login_required
def dashboard():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Inicio','<div class="card"><div class="eyebrow">Configuración inicial</div><h1>Bienvenido a Core IT</h1><p class="sub">Crea la primera empresa para comenzar a administrar su inventario.</p><a class="btn" href="{{url_for(\'companies\')}}">Crear empresa</a></div>')
    cid=a['id']; stats=c.execute('''SELECT COUNT(*) items,COALESCE(SUM(quantity),0) units,COALESCE(SUM(CASE WHEN quantity<=min_quantity THEN 1 ELSE 0 END),0) low,COUNT(DISTINCT category_id) cats FROM items WHERE company_id=?''',(cid,)).fetchone(); cats=c.execute('''SELECT COALESCE(cat.name,'Sin categoría') name,COUNT(i.id) types,COALESCE(SUM(i.quantity),0) units FROM items i LEFT JOIN categories cat ON cat.id=i.category_id WHERE i.company_id=? GROUP BY i.category_id ORDER BY units DESC LIMIT 8''',(cid,)).fetchall(); recent=c.execute('''SELECT m.*,i.name item_name FROM movements m JOIN items i ON i.id=m.item_id WHERE i.company_id=? ORDER BY m.created_at DESC LIMIT 5''',(cid,)).fetchall(); c.close()
    return page('Panel ejecutivo','''<div class="eyebrow">Panel ejecutivo</div><h1>{{active_company.name}}</h1><p class="sub">Visión general del inventario, existencias y actividad reciente.</p><div class="grid"><div class="card"><span class="label">TIPOS DE INSUMOS</span><div class="metric blue">{{s.items}}</div></div><div class="card"><span class="label">UNIDADES DISPONIBLES</span><div class="metric green">{{s.units}}</div></div><div class="card"><span class="label">CATEGORÍAS UTILIZADAS</span><div class="metric amber">{{s.cats}}</div></div><div class="card"><span class="label">ALERTAS DE STOCK</span><div class="metric red">{{s.low}}</div></div></div><div class="charts" style="margin-top:17px"><div class="card"><h2>Existencias por categoría</h2>{% for x in cats %}<p><b>{{x.name}}</b><span class="muted" style="float:right">{{x.units}} unidades · {{x.types}} tipos</span></p><div class="bar"><i style="width:{{[100,(x.units*100/(s.units or 1))]|min}}%"></i></div>{% else %}<p class="empty">Aún no hay insumos registrados.</p>{% endfor %}</div><div class="card"><h2>Actividad reciente</h2>{% for x in recent %}<p><b>{{x.type}}</b> · {{x.item_name}}<br><span class="muted">{{x.amount}} unidades · {{x.created_at}} · {{x.reason}}</span></p>{% else %}<p class="empty">Aún no hay movimientos.</p>{% endfor %}<a class="btn light" href="{{url_for('history')}}">Ver auditoría completa</a></div></div>''',s=stats,cats=cats,recent=recent)

@app.route('/users',methods=['GET','POST'])
@roles_required('admin')
def users():
    c=db()
    if request.method=='POST':
        username=request.form.get('username','').strip()
        password=request.form.get('password','')
        role=request.form.get('role','viewer')
        if not username or len(password)<6 or role not in ROLES:
            flash('Completa el usuario, una contraseña de al menos 6 caracteres y un perfil válido.')
        elif c.execute('SELECT 1 FROM users WHERE username=? COLLATE NOCASE',(username,)).fetchone():
            flash('Ese nombre de usuario ya existe.')
        else:
            try:
                c.execute('INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)',(username,generate_password_hash(password),role,now())); c.commit(); flash('Usuario creado correctamente.')
            except sqlite3.IntegrityError: flash('Ese nombre de usuario ya existe.')
        c.close(); return redirect(url_for('users'))
    rows=c.execute('SELECT * FROM users ORDER BY username').fetchall(); c.close()
    return page('Usuarios y permisos','''<div class="eyebrow">Administración</div><h1>Usuarios y permisos</h1><p class="sub">Crea usuarios y asigna uno de los tres niveles de acceso.</p><div class="card"><h2>Nuevo usuario</h2><form method="post"><div class="formgrid"><label>Usuario<input name="username" required></label><label>Contraseña inicial<input type="password" name="password" minlength="6" required></label><label>Perfil<select name="role">{% for key,label in roles.items() %}<option value="{{key}}">{{label}}</option>{% endfor %}</select></label></div><button class="btn">Crear usuario</button></form></div><div class="toolbar"><h2>Usuarios registrados</h2></div><table><thead><tr><th>Usuario</th><th>Perfil</th><th>Estado</th><th>Acciones</th></tr></thead><tbody>{% for r in rows %}<tr><td data-label="Usuario"><b>{{r.username}}</b></td><td data-label="Perfil"><span class="pill">{{roles[r.role]}}</span></td><td data-label="Estado">{{'Activo' if r.active else 'Inactivo'}}</td><td class="actions actions-cell" data-label="Acciones"><a class="btn gray" href="{{url_for('edit_user',id=r.id)}}">Editar</a>{% if r.id != session.get('user_id') %}<a class="btn" href="{{url_for('toggle_user',id=r.id)}}">{{'Desactivar' if r.active else 'Activar'}}</a><a class="btn red" href="{{url_for('delete_user',id=r.id)}}" onclick="return confirm('¿Eliminar definitivamente este usuario?')">Eliminar</a>{% endif %}</td></tr>{% endfor %}</tbody></table><div class="alert" style="margin-top:18px"><b>Administrador:</b> gestiona usuarios, empresas, categorías y puede eliminar cualquier registro. <b>Editor:</b> crea y modifica insumos, empresas y categorías, y registra movimientos, pero no puede eliminar empresas, categorías ni insumos. <b>Solo lectura:</b> únicamente consulta.</div>''',rows=rows,roles=ROLES)

@app.route('/users/edit/<int:id>',methods=['GET','POST'])
@roles_required('admin')
def edit_user(id):
    c=db(); row=c.execute('SELECT * FROM users WHERE id=?',(id,)).fetchone()
    if not row: c.close(); flash('Usuario no encontrado.'); return redirect(url_for('users'))
    if request.method=='POST':
        username=request.form.get('username','').strip(); role=request.form.get('role'); password=request.form.get('password','')
        if not username or role not in ROLES:
            flash('Completa el usuario y un perfil válido.')
        elif c.execute('SELECT 1 FROM users WHERE username=? COLLATE NOCASE AND id<>?',(username,id)).fetchone():
            flash('Ese nombre de usuario ya existe.')
        elif row['role']=='admin' and role!='admin' and count_active_admins(c,exclude_id=id)==0:
            flash('No puedes quitarle el perfil de administrador: es el único administrador activo.')
        else:
            if password: c.execute('UPDATE users SET username=?,role=?,password_hash=? WHERE id=?',(username,role,generate_password_hash(password),id))
            else: c.execute('UPDATE users SET username=?,role=? WHERE id=?',(username,role,id))
            c.commit(); c.close(); flash('Usuario actualizado.'); return redirect(url_for('users'))
    c.close(); return page('Editar usuario','''<div class="eyebrow">Administración</div><h1>Editar usuario: {{row.username}}</h1><div class="card"><form method="post"><label>Usuario<input name="username" value="{{row.username}}" required></label><label>Perfil<select name="role">{% for key,label in roles.items() %}<option value="{{key}}" {% if row.role==key %}selected{% endif %}>{{label}}</option>{% endfor %}</select></label><label>Nueva contraseña opcional<input type="password" name="password" minlength="6" placeholder="Dejar vacío para conservarla"></label><button class="btn">Guardar cambios</button> <a class="btn gray" href="{{url_for('users')}}">Cancelar</a></form></div>''',row=row,roles=ROLES)

@app.get('/users/toggle/<int:id>')
@roles_required('admin')
def toggle_user(id):
    c=db(); row=c.execute('SELECT * FROM users WHERE id=?',(id,)).fetchone()
    if not row: c.close(); flash('Usuario no encontrado.'); return redirect(url_for('users'))
    if row['id']==session.get('user_id'): c.close(); flash('No puedes desactivarte a ti mismo.'); return redirect(url_for('users'))
    if row['role']=='admin' and row['active'] and count_active_admins(c,exclude_id=id)==0:
        c.close(); flash('No puedes desactivar al único administrador activo.'); return redirect(url_for('users'))
    c.execute('UPDATE users SET active=CASE active WHEN 1 THEN 0 ELSE 1 END WHERE id=?',(id,)); c.commit(); c.close(); flash('Estado del usuario actualizado.'); return redirect(url_for('users'))

@app.get('/users/delete/<int:id>')
@roles_required('admin')
def delete_user(id):
    c=db(); row=c.execute('SELECT * FROM users WHERE id=?',(id,)).fetchone()
    if not row: c.close(); flash('Usuario no encontrado.'); return redirect(url_for('users'))
    if row['id']==session.get('user_id'): c.close(); flash('No puedes eliminar tu propio usuario.'); return redirect(url_for('users'))
    if row['role']=='admin' and count_active_admins(c,exclude_id=id)==0:
        c.close(); flash('No puedes eliminar al único administrador activo.'); return redirect(url_for('users'))
    c.execute('DELETE FROM users WHERE id=?',(id,)); c.commit(); c.close(); flash('Usuario eliminado.'); return redirect(url_for('users'))

@app.route('/companies',methods=['GET','POST'])
@roles_required('admin','editor')
def companies():
    c=db()
    if request.method=='POST':
        try: c.execute('INSERT INTO companies(name,description,created_at) VALUES(?,?,?)',(request.form['name'].strip(),request.form.get('description',''),now())); c.commit(); flash('Empresa creada correctamente.')
        except sqlite3.IntegrityError: flash('Ya existe una empresa con ese nombre.')
        c.close(); return redirect(url_for('companies'))
    rows=c.execute('SELECT c.*,COUNT(i.id) total FROM companies c LEFT JOIN items i ON i.company_id=c.id GROUP BY c.id ORDER BY c.name').fetchall(); c.close()
    return page('Empresas','''<div class="eyebrow">Configuración</div><h1>Empresas</h1><p class="sub">Cada empresa mantiene su inventario y auditoría completamente aislados.</p><div class="card"><h2>Registrar empresa</h2><form method="post"><div class="formgrid"><label>Nombre legal o comercial<input name="name" required placeholder="Ej.: Empresa Central"></label><label>Descripción<textarea name="description" placeholder="Sucursal, área o referencia"></textarea></label><div style="align-self:end"><button class="btn">Guardar empresa</button></div></div></form></div><div class="toolbar"><h2>Empresas registradas</h2></div><table><thead><tr><th>Empresa</th><th>Insumos</th><th>Descripción</th><th>Acciones</th></tr></thead><tbody>{% for r in rows %}<tr><td data-label="Empresa"><b>{{r.name}}</b></td><td data-label="Insumos">{{r.total}}</td><td data-label="Descripción">{{r.description or '—'}}</td><td class="actions actions-cell" data-label="Acciones"><a class="btn gray" href="{{url_for('edit_company',id=r.id)}}">Editar</a>{% if current_user()['role']=='admin' %}<a class="btn red" href="{{url_for('delete_company',id=r.id)}}" onclick="return confirm('¿Eliminar la empresa y todos sus datos?')">Eliminar</a>{% endif %}</td></tr>{% else %}<tr><td colspan="4" class="empty">No hay empresas.</td></tr>{% endfor %}</tbody></table>''',rows=rows)

@app.route('/companies/edit/<int:id>',methods=['GET','POST'])
@roles_required('admin','editor')
def edit_company(id):
    c=db(); row=c.execute('SELECT * FROM companies WHERE id=?',(id,)).fetchone()
    if not row: c.close(); flash('Empresa no encontrada.'); return redirect(url_for('companies'))
    if request.method=='POST':
        try:
            c.execute('UPDATE companies SET name=?,description=? WHERE id=?',(request.form['name'].strip(),request.form.get('description',''),id)); c.commit(); c.close(); flash('Empresa actualizada.'); return redirect(url_for('companies'))
        except sqlite3.IntegrityError:
            flash('Ya existe otra empresa con ese nombre.')
    c.close(); return page('Editar empresa','''<div class="eyebrow">Configuración</div><h1>Editar empresa</h1><div class="card"><form method="post"><label>Nombre legal o comercial<input name="name" value="{{row.name}}" required></label><label>Descripción<textarea name="description">{{row.description or ''}}</textarea></label><button class="btn">Guardar cambios</button> <a class="btn gray" href="{{url_for('companies')}}">Cancelar</a></form></div>''',row=row)

@app.get('/companies/delete/<int:id>')
@roles_required('admin')
def delete_company(id):
    c=db(); c.execute('DELETE FROM movements WHERE item_id IN (SELECT id FROM items WHERE company_id=?)',(id,)); c.execute('DELETE FROM items WHERE company_id=?',(id,)); c.execute('DELETE FROM companies WHERE id=?',(id,)); c.commit(); c.close(); session.pop('company_id',None); flash('Empresa eliminada.'); return redirect(url_for('companies'))

@app.route('/categories',methods=['GET','POST'])
@roles_required('admin','editor')
def categories():
    c=db()
    if request.method=='POST':
        try: c.execute('INSERT INTO categories(name) VALUES(?)',(request.form['name'].strip(),)); c.commit(); flash('Categoría creada.')
        except sqlite3.IntegrityError: flash('Esa categoría ya existe.')
        c.close(); return redirect(url_for('categories'))
    rows=c.execute('SELECT c.*,COUNT(i.id) total FROM categories c LEFT JOIN items i ON i.category_id=c.id GROUP BY c.id ORDER BY c.name').fetchall(); c.close()
    return page('Categorías','''<div class="eyebrow">Configuración</div><h1>Categorías</h1><p class="sub">Clasifica los activos para obtener reportes más claros.</p><div class="card"><form method="post"><div class="formgrid"><label>Nombre de categoría<input name="name" required placeholder="Ej.: Notebooks, Redes, Periféricos"></label><div style="align-self:end"><button class="btn">Agregar categoría</button></div></div></form></div><div class="toolbar"><h2>Catálogo de categorías</h2></div><table><thead><tr><th>Nombre</th><th>Insumos asociados</th><th>Acciones</th></tr></thead><tbody>{% for r in rows %}<tr><td data-label="Nombre"><span class="pill">{{r.name}}</span></td><td data-label="Insumos asociados">{{r.total}}</td><td class="actions actions-cell" data-label="Acciones"><a class="btn gray" href="{{url_for('edit_category',id=r.id)}}">Editar</a>{% if current_user()['role']=='admin' %}<a class="btn red" href="{{url_for('delete_category',id=r.id)}}" onclick="return confirm('¿Eliminar la categoría? Los insumos quedarán sin categoría.')">Eliminar</a>{% endif %}</td></tr>{% else %}<tr><td colspan="3" class="empty">No hay categorías.</td></tr>{% endfor %}</tbody></table>''',rows=rows)

@app.route('/categories/edit/<int:id>',methods=['GET','POST'])
@roles_required('admin','editor')
def edit_category(id):
    c=db(); row=c.execute('SELECT * FROM categories WHERE id=?',(id,)).fetchone()
    if not row: c.close(); flash('Categoría no encontrada.'); return redirect(url_for('categories'))
    if request.method=='POST':
        try: c.execute('UPDATE categories SET name=? WHERE id=?',(request.form['name'].strip(),id)); c.commit(); flash('Categoría actualizada.'); c.close(); return redirect(url_for('categories'))
        except sqlite3.IntegrityError: flash('Ya existe otra categoría con ese nombre.')
    c.close(); return page('Editar categoría','''<div class="eyebrow">Configuración</div><h1>Editar categoría</h1><div class="card"><form method="post"><label>Nombre<input name="name" value="{{row.name}}" required></label><button class="btn">Guardar cambios</button> <a class="btn gray" href="{{url_for('categories')}}">Cancelar</a></form></div>''',row=row)

@app.get('/categories/delete/<int:id>')
@roles_required('admin')
def delete_category(id):
    c=db(); c.execute('UPDATE items SET category_id=NULL WHERE category_id=?',(id,)); c.execute('DELETE FROM categories WHERE id=?',(id,)); c.commit(); c.close(); flash('Categoría eliminada.'); return redirect(url_for('categories'))

@app.get('/inventory')
@roles_required('admin','editor','viewer')
def inventory():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Inventario','<div class="alert">Primero crea una empresa desde Configuración → Empresas.</div>')
    cats=c.execute('''SELECT ca.id,ca.name,COUNT(i.id) total_items,COALESCE(SUM(i.quantity),0) total_units,COALESCE(SUM(CASE WHEN i.quantity<=i.min_quantity THEN 1 ELSE 0 END),0) low_stock FROM categories ca LEFT JOIN items i ON i.category_id=ca.id AND i.company_id=? GROUP BY ca.id,ca.name ORDER BY ca.name''',(a['id'],)).fetchall()
    unc=c.execute('SELECT COUNT(*) total_items,COALESCE(SUM(quantity),0) total_units,COALESCE(SUM(CASE WHEN quantity<=min_quantity THEN 1 ELSE 0 END),0) low_stock FROM items WHERE company_id=? AND category_id IS NULL',(a['id'],)).fetchone()
    c.close()
    groups=list(cats)
    if unc['total_items']>0:
        groups.append({'id':'none','name':'Sin categoría','total_items':unc['total_items'],'total_units':unc['total_units'],'low_stock':unc['low_stock']})
    return page('Inventario','''<div class="eyebrow">Operación</div><h1>Inventario de {{active_company.name}}</h1><p class="sub">Elegí una categoría para ver sus insumos, o cargá uno nuevo al stock.</p><div class="toolbar"><div></div><div class="actions">{% if current_user()['role']!='viewer' %}<a class="btn" href="{{url_for('new_item')}}">＋ Nuevo insumo</a>{% endif %}<a class="btn gray" href="{{url_for('inventory_list')}}">Ver todos los insumos</a></div></div><div class="cat-grid">{% for c in cats %}<a class="cat-card" href="{{url_for('inventory_list',category=c.id)}}"><div class="cat-card-top"><span class="cat-name">{{c.name}}</span>{% if c.low_stock %}<span class="pill red">{{c.low_stock}} alerta{{'s' if c.low_stock!=1 else ''}}</span>{% endif %}</div><div class="cat-stats"><div><b>{{c.total_items}}</b><span>Tipos</span></div><div><b>{{c.total_units}}</b><span>Unidades</span></div></div></a>{% else %}<p class="empty">Todavía no hay insumos ni categorías cargadas. Empezá creando un insumo nuevo.</p>{% endfor %}</div>''',cats=groups)

@app.get('/inventory/list')
@roles_required('admin','editor','viewer')
def inventory_list():
    c=db(); _,a=context(c)
    if not a: c.close(); return redirect(url_for('inventory'))
    cats=c.execute('SELECT * FROM categories ORDER BY name').fetchall()
    q=request.args.get('q','').strip(); cat=request.args.get('category',''); loc=request.args.get('location','')
    sql='''SELECT i.*,COALESCE(ca.name,'Sin categoría') category_name FROM items i LEFT JOIN categories ca ON ca.id=i.category_id WHERE i.company_id=? AND (i.name LIKE ? OR i.brand LIKE ? OR i.model LIKE ? OR i.serial LIKE ?)'''; args=[a['id']]+[f'%{q}%']*4
    cat_name=None
    if cat=='none': sql+=' AND i.category_id IS NULL'; cat_name='Sin categoría'
    elif cat:
        sql+=' AND i.category_id=?'; args.append(cat)
        m=c.execute('SELECT name FROM categories WHERE id=?',(cat,)).fetchone(); cat_name=m['name'] if m else None
    if loc: sql+=' AND i.location=?'; args.append(loc)
    rows=c.execute(sql+' ORDER BY category_name,i.name',args).fetchall()
    locs=c.execute("SELECT DISTINCT location FROM items WHERE company_id=? AND location IS NOT NULL AND location<>'' ORDER BY location",(a['id'],)).fetchall()
    c.close()
    return page('Inventario','''<div class="eyebrow">Operación</div><a class="btn gray small" href="{{url_for('inventory')}}" style="margin-bottom:10px;display:inline-block">← Categorías</a><h1>{{cat_name or 'Todos los insumos'}}</h1><p class="sub">Stock de {{active_company.name}}{% if cat_name %} · categoría "{{cat_name}}"{% endif %}.</p><div class="toolbar"><div></div><div class="actions">{% if current_user()['role']!='viewer' %}<a class="btn" href="{{url_for('new_item',category=cat)}}">＋ Nuevo insumo</a>{% endif %}<a class="btn light" href="{{url_for('movement')}}">Registrar movimiento</a><a class="btn gray" href="{{url_for('export_inventory',fmt='xlsx',**request.args)}}">Exportar Excel</a><a class="btn gray" href="{{url_for('export_inventory',fmt='pdf',**request.args)}}">Exportar PDF</a></div></div><form class="filter"><label>Buscar por nombre, marca, modelo o serie<input name="q" value="{{q}}" placeholder="Buscar en esta empresa"></label><label>Categoría<select name="category"><option value="">Todas</option><option value="none" {% if cat=='none' %}selected{% endif %}>Sin categoría</option>{% for x in cats %}<option value="{{x.id}}" {% if cat==x.id|string %}selected{% endif %}>{{x.name}}</option>{% endfor %}</select></label><label>Sede / Sector<select name="location"><option value="">Todas</option>{% for l in locs %}<option value="{{l.location}}" {% if loc==l.location %}selected{% endif %}>{{l.location}}</option>{% endfor %}</select></label><button class="btn">Buscar</button></form><table><thead><tr><th>Categoría</th><th>Insumo</th><th>Identificación</th><th>Sede</th><th>Stock</th><th>Estado</th><th>Actualizado</th><th>Acciones</th></tr></thead><tbody>{% for r in rows %}<tr><td data-label="Categoría"><span class="pill">{{r.category_name}}</span></td><td data-label="Insumo"><b>{{r.name}}</b><br><span class="muted">{{r.brand}} {{r.model}}</span></td><td data-label="Identificación">{{r.serial or 'Sin serie'}}</td><td data-label="Sede">{{r.location or '—'}}</td><td data-label="Stock"><b class="{% if r.quantity<=r.min_quantity %}pill red{% else %}pill green{% endif %}">{{r.quantity}}</b></td><td data-label="Estado">{{r.status}}</td><td data-label="Actualizado" class="muted">{{r.updated_at}}</td><td class="actions actions-cell" data-label="Acciones"><a class="btn" href="{{url_for('movement',item=r.id)}}">Movimiento</a><a class="btn gray" href="{{url_for('edit_item',id=r.id)}}">Editar</a>{% if current_user()['role']=='admin' %}<a class="btn red" href="{{url_for('delete_item',id=r.id)}}">Eliminar</a>{% endif %}</td></tr>{% else %}<tr><td colspan="8" class="empty">No hay insumos que coincidan.</td></tr>{% endfor %}</tbody></table>''',cats=cats,rows=rows,q=q,cat=cat,cat_name=cat_name,loc=loc,locs=locs)

@app.route('/inventory/nuevo',methods=['GET','POST'])
@roles_required('admin','editor')
def new_item():
    c=db(); _,a=context(c)
    if not a: c.close(); flash('Primero crea una empresa desde Configuración → Empresas.'); return redirect(url_for('inventory'))
    cats=c.execute('SELECT * FROM categories ORDER BY name').fetchall()
    sups=c.execute('SELECT * FROM suppliers WHERE company_id=? ORDER BY name',(a['id'],)).fetchall()
    locs=c.execute("SELECT DISTINCT location FROM items WHERE company_id=? AND location IS NOT NULL AND location<>'' ORDER BY location",(a['id'],)).fetchall()
    preselect=request.args.get('category','')
    if request.method=='POST':
        u=current_user(); t=now(); name=request.form['name'].strip(); qty=int(request.form.get('quantity',0)); cat_id=request.form.get('category_id') or None
        c.execute('''INSERT INTO items(company_id,category_id,name,brand,model,serial,quantity,min_quantity,status,notes,location,supplier_id,warranty_expiry,purchase_date,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(a['id'],cat_id,name,request.form.get('brand',''),request.form.get('model',''),request.form.get('serial',''),qty,int(request.form.get('min_quantity',0)),request.form.get('status','Disponible'),request.form.get('notes',''),request.form.get('location','').strip(),request.form.get('supplier_id') or None,request.form.get('warranty_expiry') or None,request.form.get('purchase_date') or None,t,t))
        log_audit(c,a['id'],name,'Alta de insumo',f'Cantidad inicial: {qty}',u['username'] if u else '—')
        c.commit(); c.close(); flash('Insumo agregado a '+a['name']+'.'); return redirect(url_for('inventory_list',category=cat_id or ''))
    c.close(); return page('Nuevo insumo','''<div class="eyebrow">Operación</div><a class="btn gray small" href="{{url_for('inventory')}}" style="margin-bottom:10px;display:inline-block">← Categorías</a><h1>Nuevo insumo</h1><p class="sub">Se va a cargar en el inventario de {{active_company.name}}.</p><div class="card"><form method="post"><div class="formgrid"><label>Categoría<select name="category_id"><option value="">Sin categoría</option>{% for x in cats %}<option value="{{x.id}}" {% if preselect==x.id|string %}selected{% endif %}>{{x.name}}</option>{% endfor %}</select></label><label>Nombre del insumo<input name="name" required></label><label>Marca<input name="brand"></label><label>Modelo<input name="model"></label><label>Número de serie (opcional)<input name="serial"></label><label>Sede / Sector<input name="location" placeholder="Ej.: Sucursal Once, Depósito, Piso 2..." list="locs"><datalist id="locs">{% for l in locs %}<option value="{{l.location}}">{% endfor %}</datalist></label><label>Cantidad inicial<input type="number" name="quantity" min="0" value="0" required></label><label>Alerta cuando sea menor o igual a<input type="number" name="min_quantity" min="0" value="0"></label><label>Estado<select name="status"><option>Disponible</option><option>En uso</option><option>Reparación</option><option>Obsoleto</option></select></label><label>Proveedor<select name="supplier_id"><option value="">Sin especificar</option>{% for s in sups %}<option value="{{s.id}}">{{s.name}}</option>{% endfor %}</select></label><label>Fecha de compra<input type="date" name="purchase_date"></label><label>Vencimiento de garantía<input type="date" name="warranty_expiry"></label></div><label>Observaciones<textarea name="notes"></textarea></label><button class="btn">Guardar insumo</button> <a class="btn gray" href="{{url_for('inventory')}}">Cancelar</a></form></div>''',cats=cats,sups=sups,locs=locs,preselect=preselect)

@app.route('/inventory/edit/<int:id>',methods=['GET','POST'])
@roles_required('admin','editor')
def edit_item(id):
    c=db(); _,a=context(c)
    if not a: c.close(); return redirect(url_for('inventory'))
    item=c.execute('SELECT * FROM items WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if not item: c.close(); flash('Insumo no encontrado.'); return redirect(url_for('inventory_list'))
    cats=c.execute('SELECT * FROM categories ORDER BY name').fetchall()
    sups=c.execute('SELECT * FROM suppliers WHERE company_id=? ORDER BY name',(a['id'],)).fetchall()
    if request.method=='POST':
        u=current_user(); t=now(); name=request.form['name'].strip(); new_min=int(request.form.get('min_quantity',0)); new_status=request.form.get('status','Disponible'); new_cat=request.form.get('category_id') or None
        changes=[]
        if item['name']!=name: changes.append(f"Nombre: «{item['name']}» → «{name}»")
        if (item['brand'] or '')!=request.form.get('brand',''): changes.append(f"Marca: «{item['brand'] or ''}» → «{request.form.get('brand','')}»")
        if (item['model'] or '')!=request.form.get('model',''): changes.append(f"Modelo: «{item['model'] or ''}» → «{request.form.get('model','')}»")
        if (item['serial'] or '')!=request.form.get('serial',''): changes.append(f"Serie: «{item['serial'] or ''}» → «{request.form.get('serial','')}»")
        if (item['location'] or '')!=request.form.get('location','').strip(): changes.append(f"Sede: «{item['location'] or ''}» → «{request.form.get('location','').strip()}»")
        if item['min_quantity']!=new_min: changes.append(f"Stock mínimo: {item['min_quantity']} → {new_min}")
        if item['status']!=new_status: changes.append(f"Estado: {item['status']} → {new_status}")
        c.execute('''UPDATE items SET category_id=?,name=?,brand=?,model=?,serial=?,min_quantity=?,status=?,notes=?,location=?,supplier_id=?,warranty_expiry=?,purchase_date=?,updated_at=? WHERE id=? AND company_id=?''',(new_cat,name,request.form.get('brand',''),request.form.get('model',''),request.form.get('serial',''),new_min,new_status,request.form.get('notes',''),request.form.get('location','').strip(),request.form.get('supplier_id') or None,request.form.get('warranty_expiry') or None,request.form.get('purchase_date') or None,t,id,a['id']))
        log_audit(c,a['id'],name,'Edición de insumo','; '.join(changes) if changes else 'Sin cambios en los campos principales.',u['username'] if u else '—')
        c.commit(); c.close(); flash('Insumo actualizado correctamente.'); return redirect(url_for('inventory_list',category=new_cat or ''))
    locs=c.execute("SELECT DISTINCT location FROM items WHERE company_id=? AND location IS NOT NULL AND location<>'' ORDER BY location",(a['id'],)).fetchall()
    c.close(); return page('Editar insumo','''<div class="eyebrow">Inventario</div><h1>Editar insumo</h1><div class="card"><form method="post"><div class="formgrid"><label>Categoría<select name="category_id"><option value="">Sin categoría</option>{% for x in cats %}<option value="{{x.id}}" {% if item.category_id==x.id %}selected{% endif %}>{{x.name}}</option>{% endfor %}</select></label><label>Nombre<input name="name" value="{{item.name}}" required></label><label>Marca<input name="brand" value="{{item.brand or ''}}"></label><label>Modelo<input name="model" value="{{item.model or ''}}"></label><label>Número de serie<input name="serial" value="{{item.serial or ''}}"></label><label>Sede / Sector<input name="location" value="{{item.location or ''}}" list="locs"><datalist id="locs">{% for l in locs %}<option value="{{l.location}}">{% endfor %}</datalist></label><label>Stock actual<input value="{{item.quantity}}" disabled></label><label>Stock mínimo<input type="number" name="min_quantity" min="0" value="{{item.min_quantity}}"></label><label>Estado<select name="status">{% for s in ['Disponible','En uso','Reparación','Obsoleto'] %}<option {% if item.status==s %}selected{% endif %}>{{s}}</option>{% endfor %}</select></label><label>Proveedor<select name="supplier_id"><option value="">Sin especificar</option>{% for s in sups %}<option value="{{s.id}}" {% if item.supplier_id==s.id %}selected{% endif %}>{{s.name}}</option>{% endfor %}</select></label><label>Fecha de compra<input type="date" name="purchase_date" value="{{item.purchase_date or ''}}"></label><label>Vencimiento de garantía<input type="date" name="warranty_expiry" value="{{item.warranty_expiry or ''}}"></label></div><label>Observaciones<textarea name="notes">{{item.notes or ''}}</textarea></label><button class="btn">Guardar cambios</button> <a class="btn gray" href="{{url_for('inventory_list')}}">Cancelar</a></form></div>''',item=item,cats=cats,sups=sups,locs=locs)

@app.route('/inventory/delete/<int:id>',methods=['GET','POST'])
@roles_required('admin')
def delete_item(id):
    c=db(); _,a=context(c)
    if not a: c.close(); return redirect(url_for('inventory'))
    item=c.execute('SELECT * FROM items WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if not item: c.close(); flash('Insumo no encontrado.'); return redirect(url_for('inventory_list'))
    if request.method=='POST':
        u=current_user(); reason=request.form.get('reason','').strip(); cat_id=item['category_id']
        if not reason:
            c.close(); flash('Debes indicar el motivo de la eliminación.'); return redirect(url_for('delete_item',id=id))
        log_audit(c,a['id'],item['name'],'Eliminación de insumo',reason,u['username'] if u else '—')
        c.execute('DELETE FROM movements WHERE item_id=?',(id,))
        c.execute('DELETE FROM items WHERE id=? AND company_id=?',(id,a['id']))
        c.commit(); c.close(); flash('Insumo eliminado correctamente.'); return redirect(url_for('inventory_list',category=cat_id or ''))
    c.close(); return page('Eliminar insumo','''<div class="eyebrow">Inventario</div><h1>Eliminar insumo</h1><div class="card"><p class="sub">Estás por eliminar <b>{{item.name}}</b> ({{item.brand}} {{item.model}}). Se perderá su historial de movimientos, pero quedará un registro en Auditoría con tu usuario, la fecha y el motivo.</p><form method="post"><label>Motivo de la eliminación (obligatorio)<textarea name="reason" required placeholder="Ej.: insumo dado de baja, cargado por error, equipo desechado..."></textarea></label><button class="btn red">Confirmar eliminación</button> <a class="btn gray" href="{{url_for('inventory_list')}}">Cancelar</a></form></div>''',item=item)

@app.route('/movement',methods=['GET','POST'])
@roles_required('admin','editor')
def movement():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Movimiento','<div class="alert">Primero crea una empresa.</div>')
    items=c.execute('SELECT i.*,COALESCE(c.name,\'Sin categoría\') category_name FROM items i LEFT JOIN categories c ON c.id=i.category_id WHERE i.company_id=? ORDER BY i.name',(a['id'],)).fetchall()
    if request.method=='POST':
        try:
            u=current_user()
            item_id=int(request.form['item_id']); amount=int(request.form['amount']); typ=request.form['type']
            item=c.execute('SELECT * FROM items WHERE id=? AND company_id=?',(item_id,a['id'])).fetchone()
            if not item or amount<=0: raise ValueError('Datos inválidos.')
            before=item['quantity']; new=before+amount if typ in ('Entrada','Devolución') else before-amount
            if typ=='Ajuste': new=amount
            if new<0: raise ValueError('La operación no puede dejar stock negativo.')
            t=now()
            c.execute('BEGIN IMMEDIATE')
            c.execute('UPDATE items SET quantity=?,updated_at=? WHERE id=? AND company_id=?',(new,t,item_id,a['id']))
            c.execute('INSERT INTO movements(item_id,type,amount,before_qty,after_qty,reason,person,username,created_at) VALUES(?,?,?,?,?,?,?,?,?)',(item_id,typ,amount,before,new,request.form['reason'].strip(),request.form.get('person',''),u['username'] if u else '—',t))
            c.commit(); flash('Movimiento registrado y agregado a la auditoría.'); return redirect(url_for('history'))
        except ValueError as e:
            c.rollback(); flash(str(e))
        except sqlite3.OperationalError:
            c.rollback(); flash('La base de datos está siendo utilizada. Cierra otras ventanas de la aplicación e inténtalo nuevamente.')
        finally:
            c.close()
    c.close(); return page('Movimiento','''<div class="eyebrow">Operación</div><h1>Registrar movimiento</h1><p class="sub">Todo cambio actualiza el stock y queda registrado con motivo, responsable y hora.</p><div class="card"><form method="post"><label>Insumo<select name="item_id" required>{% for x in items %}<option value="{{x.id}}" {% if selected==x.id|string %}selected{% endif %}>{{x.name}} · {{x.category_name}} · stock actual: {{x.quantity}}</option>{% endfor %}</select></label><div class="formgrid"><label>Tipo<select name="type"><option>Entrada</option><option>Salida</option><option>Devolución</option><option>Ajuste</option></select></label><label>Cantidad<input type="number" name="amount" min="1" required></label><label>Entregado a / Observación<input name="person" placeholder="Opcional: a quién se entrega o referencia"></label></div><label>Motivo obligatorio<textarea name="reason" required placeholder="Ej.: entrega a usuario, compra, baja por daño, inventario físico..."></textarea></label><button class="btn green">Confirmar movimiento</button></form></div>''',items=items,selected=request.args.get('item',''))

@app.get('/history')
@roles_required('admin','editor','viewer')
def history():
    c=db(); _,a=context(c)
    rows=[] if not a else c.execute('''
        SELECT m.created_at AS created_at,i.name AS item_name,type AS action,
               (amount || ' unidades · ' || before_qty || ' → ' || after_qty || ' · ' || reason) AS detail,
               COALESCE(username,person,'—') AS actor
        FROM movements m JOIN items i ON i.id=m.item_id
        WHERE i.company_id=?
        UNION ALL
        SELECT created_at,item_name,action,COALESCE(details,'') AS detail,COALESCE(username,'—') AS actor
        FROM audit_log WHERE company_id=?
        ORDER BY created_at DESC
    ''',(a['id'],a['id'])).fetchall()
    c.close()
    return page('Auditoría','''<div class="eyebrow">Control y trazabilidad</div><h1>Auditoría de movimientos</h1><p class="sub">Registro de altas, ediciones, eliminaciones y movimientos de stock en {{active_company.name if active_company else 'la empresa activa'}}.</p><div class="toolbar" style="margin-top:0"><div></div><div class="actions"><a class="btn gray" href="{{url_for('export_audit',fmt='xlsx')}}">Exportar Excel</a><a class="btn gray" href="{{url_for('export_audit',fmt='pdf')}}">Exportar PDF</a></div></div><table><thead><tr><th>Fecha</th><th>Insumo</th><th>Acción</th><th>Detalle</th><th>Realizado por</th></tr></thead><tbody>{% for r in rows %}<tr><td data-label="Fecha" class="muted mono">{{r.created_at}}</td><td data-label="Insumo"><b>{{r.item_name}}</b></td><td data-label="Acción"><span class="pill {% if r.action=='Salida' or r.action=='Eliminación de insumo' %}red{% elif r.action=='Entrada' or r.action=='Alta de insumo' %}green{% else %}amber{% endif %}">{{r.action}}</span></td><td data-label="Detalle">{{r.detail}}</td><td data-label="Realizado por">{{r.actor}}</td></tr>{% else %}<tr><td colspan="5" class="empty">Todavía no hay movimientos para esta empresa.</td></tr>{% endfor %}</tbody></table>''',rows=rows)

def build_xlsx(headers,data,sheet_title):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb=Workbook(); ws=wb.active; ws.title=sheet_title[:31]
    ws.append(headers)
    for cell in ws[1]:
        cell.font=Font(bold=True,color='FFFFFF'); cell.fill=PatternFill('solid',fgColor='0EA5C4'); cell.alignment=Alignment(vertical='center')
    for row in data: ws.append(row)
    for i,_ in enumerate(headers,1):
        col=ws.cell(row=1,column=i).column_letter
        maxlen=max([len(str(headers[i-1]))]+[len(str(r[i-1])) for r in data] or [10])
        ws.column_dimensions[col].width=min(max(maxlen+2,10),40)
    ws.freeze_panes='A2'
    buf=BytesIO(); wb.save(buf); buf.seek(0); return buf

def build_pdf(title,subtitle,headers,data):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    buf=BytesIO()
    doc=SimpleDocTemplate(buf,pagesize=landscape(A4),topMargin=16*mm,bottomMargin=14*mm,leftMargin=14*mm,rightMargin=14*mm)
    styles=getSampleStyleSheet()
    elements=[Paragraph(title,styles['Title']),Paragraph(subtitle,styles['Normal']),Spacer(1,10)]
    table_data=[headers]+[[str(x) if x is not None else '' for x in row] for row in data]
    t=Table(table_data,repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#0EA5C4')),
        ('TEXTCOLOR',(0,0),(-1,0),colors.white),
        ('FONTSIZE',(0,0),(-1,-1),7.5),
        ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
        ('GRID',(0,0),(-1,-1),0.4,colors.HexColor('#cccccc')),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f6fa')]),
        ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
        ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),
    ]))
    elements.append(t); doc.build(elements); buf.seek(0); return buf

def missing_export_libs():
    try:
        import openpyxl, reportlab  # noqa
        return None
    except ImportError as e:
        return str(e)

@app.get('/export/inventory/<fmt>')
@roles_required('admin','editor','viewer')
def export_inventory(fmt):
    err=missing_export_libs()
    if err: flash('Para exportar hace falta instalar dependencias adicionales. Ejecuta en una consola: pip install openpyxl reportlab'); return redirect(url_for('inventory_list'))
    c=db(); _,a=context(c)
    if not a: c.close(); flash('Primero selecciona una empresa.'); return redirect(url_for('inventory'))
    q=request.args.get('q','').strip(); cat=request.args.get('category',''); loc=request.args.get('location','')
    sql='''SELECT i.*,COALESCE(ca.name,'Sin categoría') category_name FROM items i LEFT JOIN categories ca ON ca.id=i.category_id WHERE i.company_id=? AND (i.name LIKE ? OR i.brand LIKE ? OR i.model LIKE ? OR i.serial LIKE ?)'''; args=[a['id']]+[f'%{q}%']*4
    if cat=='none': sql+=' AND i.category_id IS NULL'
    elif cat: sql+=' AND i.category_id=?'; args.append(cat)
    if loc: sql+=' AND i.location=?'; args.append(loc)
    rows=c.execute(sql+' ORDER BY category_name,i.name',args).fetchall(); c.close()
    headers=['Categoría','Insumo','Marca','Modelo','Serie','Sede/Sector','Stock','Mínimo','Estado','Actualizado']
    data=[[r['category_name'],r['name'],r['brand'] or '',r['model'] or '',r['serial'] or '',r['location'] or '',r['quantity'],r['min_quantity'],r['status'],r['updated_at']] for r in rows]
    fname=f"inventario_{a['name'].replace(' ','_')}_{datetime.now().strftime('%Y%m%d_%H%M')}"
    if fmt=='xlsx':
        buf=build_xlsx(headers,data,'Inventario')
        return send_file(buf,as_attachment=True,download_name=fname+'.xlsx',mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    elif fmt=='pdf':
        buf=build_pdf(f"Inventario — {a['name']}",f"Generado el {now()}"+(f" · Filtro: {q or cat or loc}" if (q or cat or loc) else ''),headers,data)
        return send_file(buf,as_attachment=True,download_name=fname+'.pdf',mimetype='application/pdf')
    flash('Formato de exportación no válido.'); return redirect(url_for('inventory_list'))

@app.get('/export/audit/<fmt>')
@roles_required('admin','editor','viewer')
def export_audit(fmt):
    err=missing_export_libs()
    if err: flash('Para exportar hace falta instalar dependencias adicionales. Ejecuta en una consola: pip install openpyxl reportlab'); return redirect(url_for('history'))
    c=db(); _,a=context(c)
    if not a: c.close(); flash('Primero selecciona una empresa.'); return redirect(url_for('history'))
    rows=c.execute('''
        SELECT m.created_at AS created_at,i.name AS item_name,type AS action,
               (amount || ' unidades · ' || before_qty || ' → ' || after_qty || ' · ' || reason) AS detail,
               COALESCE(username,person,'—') AS actor
        FROM movements m JOIN items i ON i.id=m.item_id
        WHERE i.company_id=?
        UNION ALL
        SELECT created_at,item_name,action,COALESCE(details,'') AS detail,COALESCE(username,'—') AS actor
        FROM audit_log WHERE company_id=?
        ORDER BY created_at DESC
    ''',(a['id'],a['id'])).fetchall(); c.close()
    headers=['Fecha','Insumo','Acción','Detalle','Realizado por']
    data=[[r['created_at'],r['item_name'],r['action'],r['detail'],r['actor']] for r in rows]
    fname=f"auditoria_{a['name'].replace(' ','_')}_{datetime.now().strftime('%Y%m%d_%H%M')}"
    if fmt=='xlsx':
        buf=build_xlsx(headers,data,'Auditoría')
        return send_file(buf,as_attachment=True,download_name=fname+'.xlsx',mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    elif fmt=='pdf':
        buf=build_pdf(f"Auditoría — {a['name']}",f"Generado el {now()}",headers,data)
        return send_file(buf,as_attachment=True,download_name=fname+'.pdf',mimetype='application/pdf')
    flash('Formato de exportación no válido.'); return redirect(url_for('history'))

# ============================================================================
#  PROVEEDORES Y GARANTÍAS
# ============================================================================
@app.route('/suppliers',methods=['GET','POST'])
@roles_required('admin','editor','viewer')
def suppliers():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Proveedores','<div class="alert">Primero crea una empresa desde Configuración → Empresas.</div>')
    if request.method=='POST':
        if current_user()['role']=='viewer': c.close(); flash('Tu perfil es de solo lectura.'); return redirect(url_for('suppliers'))
        t=now(); name=request.form['name'].strip()
        c.execute('INSERT INTO suppliers(company_id,name,contact_name,phone,email,notes,created_at) VALUES(?,?,?,?,?,?,?)',(a['id'],name,request.form.get('contact_name',''),request.form.get('phone',''),request.form.get('email',''),request.form.get('notes',''),t))
        log_audit(c,a['id'],name,'Alta de proveedor','',current_user()['username'])
        c.commit(); c.close(); flash('Proveedor agregado.'); return redirect(url_for('suppliers'))
    rows=c.execute('SELECT * FROM suppliers WHERE company_id=? ORDER BY name',(a['id'],)).fetchall()
    today=datetime.now().strftime('%Y-%m-%d')
    soon=(datetime.now()+__import__('datetime').timedelta(days=60)).strftime('%Y-%m-%d')
    warranties=c.execute("SELECT i.*,COALESCE(s.name,'—') supplier_name FROM items i LEFT JOIN suppliers s ON s.id=i.supplier_id WHERE i.company_id=? AND i.warranty_expiry IS NOT NULL AND i.warranty_expiry<>'' AND i.warranty_expiry<=? ORDER BY i.warranty_expiry",(a['id'],soon)).fetchall()
    c.close()
    return page('Garantías y proveedores','''<div class="eyebrow">Gestión IT</div><h1>Garantías y proveedores</h1><p class="sub">Directorio de proveedores y control de vencimiento de garantías de {{active_company.name}}.</p>{% if current_user()['role']!='viewer' %}<div class="card"><h2>Nuevo proveedor</h2><form method="post"><div class="formgrid"><label>Nombre<input name="name" required></label><label>Contacto<input name="contact_name"></label><label>Teléfono<input name="phone"></label></div><div class="formgrid"><label>Email<input type="email" name="email"></label><label>Notas<input name="notes"></label><div></div></div><button class="btn">Guardar proveedor</button></form></div>{% endif %}<div class="toolbar"><h2>Proveedores registrados</h2></div><table><thead><tr><th>Nombre</th><th>Contacto</th><th>Teléfono</th><th>Email</th></tr></thead><tbody>{% for r in rows %}<tr><td data-label="Nombre"><b>{{r.name}}</b></td><td data-label="Contacto">{{r.contact_name or '—'}}</td><td data-label="Teléfono">{{r.phone or '—'}}</td><td data-label="Email">{{r.email or '—'}}</td></tr>{% else %}<tr><td colspan="4" class="empty">No hay proveedores cargados.</td></tr>{% endfor %}</tbody></table><div class="toolbar"><h2>Garantías por vencer o vencidas (próximos 60 días)</h2></div><table><thead><tr><th>Insumo</th><th>Proveedor</th><th>Vence</th><th>Estado</th></tr></thead><tbody>{% for w in warranties %}<tr><td data-label="Insumo"><b>{{w.name}}</b></td><td data-label="Proveedor">{{w.supplier_name}}</td><td data-label="Vence" class="mono">{{w.warranty_expiry}}</td><td data-label="Estado"><span class="pill {% if w.warranty_expiry<today %}red{% else %}amber{% endif %}">{{'Vencida' if w.warranty_expiry<today else 'Por vencer'}}</span></td></tr>{% else %}<tr><td colspan="4" class="empty">No hay garantías próximas a vencer.</td></tr>{% endfor %}</tbody></table>''',rows=rows,warranties=warranties,today=today)

# ============================================================================
#  MANTENIMIENTO PREVENTIVO
# ============================================================================
@app.route('/maintenance',methods=['GET','POST'])
@roles_required('admin','editor','viewer')
def maintenance():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Mantenimiento','<div class="alert">Primero crea una empresa desde Configuración → Empresas.</div>')
    items=c.execute('SELECT id,name FROM items WHERE company_id=? ORDER BY name',(a['id'],)).fetchall()
    if request.method=='POST':
        if current_user()['role']=='viewer': c.close(); flash('Tu perfil es de solo lectura.'); return redirect(url_for('maintenance'))
        t=now(); title=request.form['title'].strip()
        c.execute('INSERT INTO maintenance(company_id,item_id,title,type,frequency_days,last_done,next_due,assignee,status,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(a['id'],request.form.get('item_id') or None,title,request.form.get('type',''),request.form.get('frequency_days') or None,request.form.get('last_done') or None,request.form.get('next_due') or None,request.form.get('assignee',''),'Programado',request.form.get('notes',''),t,t))
        log_audit(c,a['id'],title,'Alta de mantenimiento','',current_user()['username'])
        c.commit(); c.close(); flash('Tarea de mantenimiento creada.'); return redirect(url_for('maintenance'))
    today=datetime.now().strftime('%Y-%m-%d')
    rows=c.execute('''SELECT mt.*,i.name item_name FROM maintenance mt LEFT JOIN items i ON i.id=mt.item_id WHERE mt.company_id=? ORDER BY (mt.status='Realizado'), mt.next_due IS NULL, mt.next_due''',(a['id'],)).fetchall()
    c.close()
    return page('Mantenimiento preventivo','''<div class="eyebrow">Operación</div><h1>Mantenimiento preventivo</h1><p class="sub">Programá y hacé seguimiento de tareas de mantenimiento en {{active_company.name}}.</p>{% if current_user()['role']!='viewer' %}<div class="card"><h2>Nueva tarea</h2><form method="post"><div class="formgrid"><label>Título<input name="title" required placeholder="Ej.: Limpieza de filtros AC sala servidores"></label><label>Insumo relacionado (opcional)<select name="item_id"><option value="">Sin especificar</option>{% for x in items %}<option value="{{x.id}}">{{x.name}}</option>{% endfor %}</select></label><label>Tipo<input name="type" placeholder="Ej.: Limpieza, Calibración, Revisión"></label></div><div class="formgrid"><label>Frecuencia (días)<input type="number" name="frequency_days" min="1" placeholder="Ej.: 90"></label><label>Última realización<input type="date" name="last_done"></label><label>Próxima fecha<input type="date" name="next_due"></label></div><label>Responsable<input name="assignee"></label><label>Notas<textarea name="notes"></textarea></label><button class="btn">Guardar tarea</button></form></div>{% endif %}<div class="toolbar"><h2>Tareas programadas</h2></div><table><thead><tr><th>Tarea</th><th>Insumo</th><th>Frecuencia</th><th>Próxima fecha</th><th>Responsable</th><th>Estado</th><th>Acciones</th></tr></thead><tbody>{% for r in rows %}<tr><td data-label="Tarea"><b>{{r.title}}</b>{% if r.type %}<br><span class="muted">{{r.type}}</span>{% endif %}</td><td data-label="Insumo">{{r.item_name or '—'}}</td><td data-label="Frecuencia">{{(r.frequency_days ~ ' días') if r.frequency_days else '—'}}</td><td data-label="Próxima fecha" class="mono">{{r.next_due or '—'}}</td><td data-label="Responsable">{{r.assignee or '—'}}</td><td data-label="Estado"><span class="pill {% if r.status=='Realizado' %}green{% elif r.next_due and r.next_due<today and r.status!='Realizado' %}red{% else %}amber{% endif %}">{{'Vencido' if (r.next_due and r.next_due<today and r.status!='Realizado') else r.status}}</span></td><td class="actions actions-cell" data-label="Acciones">{% if current_user()['role']!='viewer' %}{% if r.status!='Realizado' %}<a class="btn green" href="{{url_for('maintenance_done',id=r.id)}}">Marcar realizado</a>{% endif %}<a class="btn gray" href="{{url_for('edit_maintenance',id=r.id)}}">Editar</a>{% endif %}{% if current_user()['role']=='admin' %}<a class="btn red" href="{{url_for('delete_maintenance',id=r.id)}}" onclick="return confirm('¿Eliminar esta tarea?')">Eliminar</a>{% endif %}</td></tr>{% else %}<tr><td colspan="7" class="empty">No hay tareas de mantenimiento cargadas.</td></tr>{% endfor %}</tbody></table>''',rows=rows,items=items,today=today)

@app.route('/maintenance/edit/<int:id>',methods=['GET','POST'])
@roles_required('admin','editor')
def edit_maintenance(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM maintenance WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if not row: c.close(); flash('Tarea no encontrada.'); return redirect(url_for('maintenance'))
    items=c.execute('SELECT id,name FROM items WHERE company_id=? ORDER BY name',(a['id'],)).fetchall()
    if request.method=='POST':
        t=now()
        c.execute('UPDATE maintenance SET item_id=?,title=?,type=?,frequency_days=?,last_done=?,next_due=?,assignee=?,status=?,notes=?,updated_at=? WHERE id=?',(request.form.get('item_id') or None,request.form['title'].strip(),request.form.get('type',''),request.form.get('frequency_days') or None,request.form.get('last_done') or None,request.form.get('next_due') or None,request.form.get('assignee',''),request.form.get('status'),request.form.get('notes',''),t,id))
        log_audit(c,a['id'],request.form['title'].strip(),'Edición de mantenimiento','',current_user()['username'])
        c.commit(); c.close(); flash('Tarea actualizada.'); return redirect(url_for('maintenance'))
    c.close(); return page('Editar mantenimiento','''<div class="eyebrow">Operación</div><h1>Editar tarea de mantenimiento</h1><div class="card"><form method="post"><div class="formgrid"><label>Título<input name="title" value="{{row.title}}" required></label><label>Insumo relacionado<select name="item_id"><option value="">Sin especificar</option>{% for x in items %}<option value="{{x.id}}" {% if row.item_id==x.id %}selected{% endif %}>{{x.name}}</option>{% endfor %}</select></label><label>Tipo<input name="type" value="{{row.type or ''}}"></label></div><div class="formgrid"><label>Frecuencia (días)<input type="number" name="frequency_days" value="{{row.frequency_days or ''}}"></label><label>Última realización<input type="date" name="last_done" value="{{row.last_done or ''}}"></label><label>Próxima fecha<input type="date" name="next_due" value="{{row.next_due or ''}}"></label></div><div class="formgrid"><label>Responsable<input name="assignee" value="{{row.assignee or ''}}"></label><label>Estado<select name="status">{% for s in statuses %}<option {% if row.status==s %}selected{% endif %}>{{s}}</option>{% endfor %}</select></label><div></div></div><label>Notas<textarea name="notes">{{row.notes or ''}}</textarea></label><button class="btn">Guardar cambios</button> <a class="btn gray" href="{{url_for('maintenance')}}">Cancelar</a></form></div>''',row=row,items=items,statuses=MAINT_STATUSES)

@app.get('/maintenance/done/<int:id>')
@roles_required('admin','editor')
def maintenance_done(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM maintenance WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if not row: c.close(); flash('Tarea no encontrada.'); return redirect(url_for('maintenance'))
    today=datetime.now()
    next_due=None
    if row['frequency_days']:
        from datetime import timedelta
        next_due=(today+timedelta(days=int(row['frequency_days']))).strftime('%Y-%m-%d')
    c.execute('UPDATE maintenance SET status=?,last_done=?,next_due=?,updated_at=? WHERE id=?',('Realizado' if not next_due else 'Programado',today.strftime('%Y-%m-%d'),next_due,now(),id))
    log_audit(c,a['id'],row['title'],'Mantenimiento realizado',f"Próxima fecha: {next_due or 'sin programar'}",current_user()['username'])
    c.commit(); c.close(); flash('Tarea marcada como realizada.'); return redirect(url_for('maintenance'))

@app.get('/maintenance/delete/<int:id>')
@roles_required('admin')
def delete_maintenance(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM maintenance WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if row:
        log_audit(c,a['id'],row['title'],'Eliminación de mantenimiento','',current_user()['username'])
        c.execute('DELETE FROM maintenance WHERE id=?',(id,)); c.commit(); flash('Tarea eliminada.')
    c.close(); return redirect(url_for('maintenance'))

# ============================================================================
#  LICENCIAS Y SOFTWARE
# ============================================================================
@app.route('/licenses',methods=['GET','POST'])
@roles_required('admin','editor','viewer')
def licenses():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Licencias','<div class="alert">Primero crea una empresa desde Configuración → Empresas.</div>')
    if request.method=='POST':
        if current_user()['role']=='viewer': c.close(); flash('Tu perfil es de solo lectura.'); return redirect(url_for('licenses'))
        t=now(); name=request.form['name'].strip()
        c.execute('INSERT INTO licenses(company_id,name,vendor,license_type,seats_total,seats_used,purchase_date,expiry_date,cost,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(a['id'],name,request.form.get('vendor',''),request.form.get('license_type',''),int(request.form.get('seats_total') or 1),int(request.form.get('seats_used') or 0),request.form.get('purchase_date') or None,request.form.get('expiry_date') or None,request.form.get('cost',''),request.form.get('notes',''),t,t))
        log_audit(c,a['id'],name,'Alta de licencia','',current_user()['username'])
        c.commit(); c.close(); flash('Licencia agregada.'); return redirect(url_for('licenses'))
    today=datetime.now().strftime('%Y-%m-%d')
    from datetime import timedelta
    soon=(datetime.now()+timedelta(days=30)).strftime('%Y-%m-%d')
    rows=c.execute('SELECT * FROM licenses WHERE company_id=? ORDER BY (expiry_date IS NULL), expiry_date',(a['id'],)).fetchall()
    c.close()
    return page('Licencias y software','''<div class="eyebrow">Gestión IT</div><h1>Licencias y software</h1><p class="sub">Control de licencias, asientos y vencimientos de {{active_company.name}}.</p>{% if current_user()['role']!='viewer' %}<div class="card"><h2>Nueva licencia</h2><form method="post"><div class="formgrid"><label>Nombre del software<input name="name" required></label><label>Proveedor / fabricante<input name="vendor"></label><label>Tipo<input name="license_type" placeholder="Ej.: Suscripción, Perpetua, OEM"></label></div><div class="formgrid"><label>Asientos totales<input type="number" name="seats_total" min="1" value="1"></label><label>Asientos usados<input type="number" name="seats_used" min="0" value="0"></label><label>Costo<input name="cost" placeholder="Ej.: USD 120/año"></label></div><div class="formgrid"><label>Fecha de compra<input type="date" name="purchase_date"></label><label>Vencimiento<input type="date" name="expiry_date"></label><div></div></div><label>Notas<textarea name="notes"></textarea></label><button class="btn">Guardar licencia</button></form></div>{% endif %}<div class="toolbar"><h2>Licencias registradas</h2></div><table><thead><tr><th>Software</th><th>Proveedor</th><th>Asientos</th><th>Vencimiento</th><th>Estado</th><th>Acciones</th></tr></thead><tbody>{% for r in rows %}<tr><td data-label="Software"><b>{{r.name}}</b><br><span class="muted">{{r.license_type or ''}}</span></td><td data-label="Proveedor">{{r.vendor or '—'}}</td><td data-label="Asientos" class="mono">{{r.seats_used}}/{{r.seats_total}}</td><td data-label="Vencimiento" class="mono">{{r.expiry_date or 'Sin vencimiento'}}</td><td data-label="Estado">{% if not r.expiry_date %}<span class="pill cyan">Vigente</span>{% elif r.expiry_date<today %}<span class="pill red">Vencida</span>{% elif r.expiry_date<=soon %}<span class="pill amber">Por vencer</span>{% else %}<span class="pill green">Vigente</span>{% endif %}</td><td class="actions actions-cell" data-label="Acciones"><a class="btn gray" href="{{url_for('edit_license',id=r.id)}}">Editar</a>{% if current_user()['role']=='admin' %}<a class="btn red" href="{{url_for('delete_license',id=r.id)}}" onclick="return confirm('¿Eliminar esta licencia?')">Eliminar</a>{% endif %}</td></tr>{% else %}<tr><td colspan="6" class="empty">No hay licencias cargadas.</td></tr>{% endfor %}</tbody></table>''',rows=rows,today=today,soon=soon)

@app.route('/licenses/edit/<int:id>',methods=['GET','POST'])
@roles_required('admin','editor')
def edit_license(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM licenses WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if not row: c.close(); flash('Licencia no encontrada.'); return redirect(url_for('licenses'))
    if request.method=='POST':
        t=now()
        c.execute('UPDATE licenses SET name=?,vendor=?,license_type=?,seats_total=?,seats_used=?,purchase_date=?,expiry_date=?,cost=?,notes=?,updated_at=? WHERE id=?',(request.form['name'].strip(),request.form.get('vendor',''),request.form.get('license_type',''),int(request.form.get('seats_total') or 1),int(request.form.get('seats_used') or 0),request.form.get('purchase_date') or None,request.form.get('expiry_date') or None,request.form.get('cost',''),request.form.get('notes',''),t,id))
        log_audit(c,a['id'],request.form['name'].strip(),'Edición de licencia','',current_user()['username'])
        c.commit(); c.close(); flash('Licencia actualizada.'); return redirect(url_for('licenses'))
    c.close(); return page('Editar licencia','''<div class="eyebrow">Gestión IT</div><h1>Editar licencia</h1><div class="card"><form method="post"><div class="formgrid"><label>Nombre<input name="name" value="{{row.name}}" required></label><label>Proveedor<input name="vendor" value="{{row.vendor or ''}}"></label><label>Tipo<input name="license_type" value="{{row.license_type or ''}}"></label></div><div class="formgrid"><label>Asientos totales<input type="number" name="seats_total" value="{{row.seats_total}}"></label><label>Asientos usados<input type="number" name="seats_used" value="{{row.seats_used}}"></label><label>Costo<input name="cost" value="{{row.cost or ''}}"></label></div><div class="formgrid"><label>Fecha de compra<input type="date" name="purchase_date" value="{{row.purchase_date or ''}}"></label><label>Vencimiento<input type="date" name="expiry_date" value="{{row.expiry_date or ''}}"></label><div></div></div><label>Notas<textarea name="notes">{{row.notes or ''}}</textarea></label><button class="btn">Guardar cambios</button> <a class="btn gray" href="{{url_for('licenses')}}">Cancelar</a></form></div>''',row=row)

@app.get('/licenses/delete/<int:id>')
@roles_required('admin')
def delete_license(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM licenses WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if row:
        log_audit(c,a['id'],row['name'],'Eliminación de licencia','',current_user()['username'])
        c.execute('DELETE FROM licenses WHERE id=?',(id,)); c.commit(); flash('Licencia eliminada.')
    c.close(); return redirect(url_for('licenses'))

# ============================================================================
#  SERVIDORES
# ============================================================================
@app.route('/servers',methods=['GET','POST'])
@roles_required('admin','editor','viewer')
def servers():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Servidores','<div class="alert">Primero crea una empresa desde Configuración → Empresas.</div>')
    if request.method=='POST':
        if current_user()['role']=='viewer': c.close(); flash('Tu perfil es de solo lectura.'); return redirect(url_for('servers'))
        t=now(); name=request.form['name'].strip()
        c.execute('INSERT INTO servers(company_id,name,ip,os,role,cpu,ram,disk,location,status,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(a['id'],name,request.form.get('ip',''),request.form.get('os',''),request.form.get('role',''),request.form.get('cpu',''),request.form.get('ram',''),request.form.get('disk',''),request.form.get('location',''),request.form.get('status','Activo'),request.form.get('notes',''),t,t))
        log_audit(c,a['id'],name,'Alta de servidor','',current_user()['username'])
        c.commit(); c.close(); flash('Servidor agregado.'); return redirect(url_for('servers'))
    rows=c.execute('SELECT * FROM servers WHERE company_id=? ORDER BY name',(a['id'],)).fetchall()
    c.close()
    return page('Servidores','''<div class="eyebrow">Gestión IT</div><h1>Servidores</h1><p class="sub">Inventario técnico de servidores de {{active_company.name}}.</p>{% if current_user()['role']!='viewer' %}<div class="card"><h2>Nuevo servidor</h2><form method="post"><div class="formgrid"><label>Nombre / hostname<input name="name" required></label><label>IP<input name="ip" placeholder="192.168.1.10"></label><label>Sistema operativo<input name="os"></label></div><div class="formgrid"><label>Rol / función<input name="role" placeholder="Ej.: Controlador de dominio, archivos, backup"></label><label>CPU<input name="cpu"></label><label>RAM<input name="ram"></label></div><div class="formgrid"><label>Disco<input name="disk"></label><label>Ubicación<input name="location"></label><label>Estado<select name="status">{% for s in statuses %}<option>{{s}}</option>{% endfor %}</select></label></div><label>Notas<textarea name="notes"></textarea></label><button class="btn">Guardar servidor</button></form></div>{% endif %}<div class="toolbar"><h2>Servidores registrados</h2></div><table><thead><tr><th>Nombre</th><th>IP</th><th>SO</th><th>Rol</th><th>Recursos</th><th>Estado</th><th>Acciones</th></tr></thead><tbody>{% for r in rows %}<tr><td data-label="Nombre"><b>{{r.name}}</b><br><span class="muted">{{r.location or ''}}</span></td><td data-label="IP" class="mono">{{r.ip or '—'}}</td><td data-label="SO">{{r.os or '—'}}</td><td data-label="Rol">{{r.role or '—'}}</td><td data-label="Recursos" class="muted">{{r.cpu or '—'}} · {{r.ram or '—'}} · {{r.disk or '—'}}</td><td data-label="Estado"><span class="pill {% if r.status=='Activo' %}green{% elif r.status=='Mantenimiento' %}amber{% else %}gray{% endif %}">{{r.status}}</span></td><td class="actions actions-cell" data-label="Acciones"><a class="btn gray" href="{{url_for('edit_server',id=r.id)}}">Editar</a>{% if current_user()['role']=='admin' %}<a class="btn red" href="{{url_for('delete_server',id=r.id)}}" onclick="return confirm('¿Eliminar este servidor?')">Eliminar</a>{% endif %}</td></tr>{% else %}<tr><td colspan="7" class="empty">No hay servidores cargados.</td></tr>{% endfor %}</tbody></table>''',rows=rows,statuses=SERVER_STATUSES)

@app.route('/servers/edit/<int:id>',methods=['GET','POST'])
@roles_required('admin','editor')
def edit_server(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM servers WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if not row: c.close(); flash('Servidor no encontrado.'); return redirect(url_for('servers'))
    if request.method=='POST':
        t=now()
        c.execute('UPDATE servers SET name=?,ip=?,os=?,role=?,cpu=?,ram=?,disk=?,location=?,status=?,notes=?,updated_at=? WHERE id=?',(request.form['name'].strip(),request.form.get('ip',''),request.form.get('os',''),request.form.get('role',''),request.form.get('cpu',''),request.form.get('ram',''),request.form.get('disk',''),request.form.get('location',''),request.form.get('status'),request.form.get('notes',''),t,id))
        log_audit(c,a['id'],request.form['name'].strip(),'Edición de servidor','',current_user()['username'])
        c.commit(); c.close(); flash('Servidor actualizado.'); return redirect(url_for('servers'))
    c.close(); return page('Editar servidor','''<div class="eyebrow">Gestión IT</div><h1>Editar servidor</h1><div class="card"><form method="post"><div class="formgrid"><label>Nombre<input name="name" value="{{row.name}}" required></label><label>IP<input name="ip" value="{{row.ip or ''}}"></label><label>Sistema operativo<input name="os" value="{{row.os or ''}}"></label></div><div class="formgrid"><label>Rol<input name="role" value="{{row.role or ''}}"></label><label>CPU<input name="cpu" value="{{row.cpu or ''}}"></label><label>RAM<input name="ram" value="{{row.ram or ''}}"></label></div><div class="formgrid"><label>Disco<input name="disk" value="{{row.disk or ''}}"></label><label>Ubicación<input name="location" value="{{row.location or ''}}"></label><label>Estado<select name="status">{% for s in statuses %}<option {% if row.status==s %}selected{% endif %}>{{s}}</option>{% endfor %}</select></label></div><label>Notas<textarea name="notes">{{row.notes or ''}}</textarea></label><button class="btn">Guardar cambios</button> <a class="btn gray" href="{{url_for('servers')}}">Cancelar</a></form></div>''',row=row,statuses=SERVER_STATUSES)

@app.get('/servers/delete/<int:id>')
@roles_required('admin')
def delete_server(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM servers WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if row:
        log_audit(c,a['id'],row['name'],'Eliminación de servidor','',current_user()['username'])
        c.execute('DELETE FROM servers WHERE id=?',(id,)); c.commit(); flash('Servidor eliminado.')
    c.close(); return redirect(url_for('servers'))

# ============================================================================
#  BACKUPS Y CONTINUIDAD OPERATIVA
# ============================================================================
@app.route('/backups',methods=['GET','POST'])
@roles_required('admin','editor','viewer')
def backups():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Backups','<div class="alert">Primero crea una empresa desde Configuración → Empresas.</div>')
    if request.method=='POST':
        if current_user()['role']=='viewer': c.close(); flash('Tu perfil es de solo lectura.'); return redirect(url_for('backups'))
        t=now(); name=request.form['name'].strip()
        c.execute('INSERT INTO backups(company_id,name,backup_type,frequency,last_success,next_scheduled,location,responsible,status,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(a['id'],name,request.form.get('backup_type',''),request.form.get('frequency',''),request.form.get('last_success') or None,request.form.get('next_scheduled') or None,request.form.get('location',''),request.form.get('responsible',''),request.form.get('status','OK'),request.form.get('notes',''),t,t))
        log_audit(c,a['id'],name,'Alta de backup','',current_user()['username'])
        c.commit(); c.close(); flash('Backup registrado.'); return redirect(url_for('backups'))
    rows=c.execute('SELECT * FROM backups WHERE company_id=? ORDER BY name',(a['id'],)).fetchall()
    c.close()
    return page('Backups y continuidad operativa','''<div class="eyebrow">Gestión IT</div><h1>Backups y continuidad operativa</h1><p class="sub">Seguimiento de copias de seguridad de {{active_company.name}}.</p>{% if current_user()['role']!='viewer' %}<div class="card"><h2>Nuevo backup</h2><form method="post"><div class="formgrid"><label>Sistema / insumo respaldado<input name="name" required placeholder="Ej.: Servidor de archivos"></label><label>Tipo<input name="backup_type" placeholder="Ej.: Completo, Incremental"></label><label>Frecuencia<input name="frequency" placeholder="Ej.: Diario, Semanal"></label></div><div class="formgrid"><label>Último éxito<input type="date" name="last_success"></label><label>Próximo programado<input type="date" name="next_scheduled"></label><label>Estado<select name="status">{% for s in statuses %}<option>{{s}}</option>{% endfor %}</select></label></div><div class="formgrid"><label>Ubicación de guardado<input name="location" placeholder="Ej.: NAS local, nube"></label><label>Responsable<input name="responsible"></label><div></div></div><label>Notas<textarea name="notes"></textarea></label><button class="btn">Guardar</button></form></div>{% endif %}<div class="toolbar"><h2>Backups registrados</h2></div><table><thead><tr><th>Sistema</th><th>Tipo</th><th>Frecuencia</th><th>Último éxito</th><th>Próximo</th><th>Estado</th><th>Acciones</th></tr></thead><tbody>{% for r in rows %}<tr><td data-label="Sistema"><b>{{r.name}}</b><br><span class="muted">{{r.location or ''}}</span></td><td data-label="Tipo">{{r.backup_type or '—'}}</td><td data-label="Frecuencia">{{r.frequency or '—'}}</td><td data-label="Último éxito" class="mono">{{r.last_success or '—'}}</td><td data-label="Próximo" class="mono">{{r.next_scheduled or '—'}}</td><td data-label="Estado"><span class="pill {% if r.status=='OK' %}green{% elif r.status=='Atrasado' %}amber{% else %}red{% endif %}">{{r.status}}</span></td><td class="actions actions-cell" data-label="Acciones"><a class="btn gray" href="{{url_for('edit_backup',id=r.id)}}">Editar</a>{% if current_user()['role']=='admin' %}<a class="btn red" href="{{url_for('delete_backup',id=r.id)}}" onclick="return confirm('¿Eliminar este registro?')">Eliminar</a>{% endif %}</td></tr>{% else %}<tr><td colspan="7" class="empty">No hay backups registrados.</td></tr>{% endfor %}</tbody></table>''',rows=rows,statuses=BACKUP_STATUSES)

@app.route('/backups/edit/<int:id>',methods=['GET','POST'])
@roles_required('admin','editor')
def edit_backup(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM backups WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if not row: c.close(); flash('Registro no encontrado.'); return redirect(url_for('backups'))
    if request.method=='POST':
        t=now()
        c.execute('UPDATE backups SET name=?,backup_type=?,frequency=?,last_success=?,next_scheduled=?,location=?,responsible=?,status=?,notes=?,updated_at=? WHERE id=?',(request.form['name'].strip(),request.form.get('backup_type',''),request.form.get('frequency',''),request.form.get('last_success') or None,request.form.get('next_scheduled') or None,request.form.get('location',''),request.form.get('responsible',''),request.form.get('status'),request.form.get('notes',''),t,id))
        log_audit(c,a['id'],request.form['name'].strip(),'Edición de backup','',current_user()['username'])
        c.commit(); c.close(); flash('Backup actualizado.'); return redirect(url_for('backups'))
    c.close(); return page('Editar backup','''<div class="eyebrow">Gestión IT</div><h1>Editar backup</h1><div class="card"><form method="post"><div class="formgrid"><label>Sistema<input name="name" value="{{row.name}}" required></label><label>Tipo<input name="backup_type" value="{{row.backup_type or ''}}"></label><label>Frecuencia<input name="frequency" value="{{row.frequency or ''}}"></label></div><div class="formgrid"><label>Último éxito<input type="date" name="last_success" value="{{row.last_success or ''}}"></label><label>Próximo programado<input type="date" name="next_scheduled" value="{{row.next_scheduled or ''}}"></label><label>Estado<select name="status">{% for s in statuses %}<option {% if row.status==s %}selected{% endif %}>{{s}}</option>{% endfor %}</select></label></div><div class="formgrid"><label>Ubicación<input name="location" value="{{row.location or ''}}"></label><label>Responsable<input name="responsible" value="{{row.responsible or ''}}"></label><div></div></div><label>Notas<textarea name="notes">{{row.notes or ''}}</textarea></label><button class="btn">Guardar cambios</button> <a class="btn gray" href="{{url_for('backups')}}">Cancelar</a></form></div>''',row=row,statuses=BACKUP_STATUSES)

@app.get('/backups/delete/<int:id>')
@roles_required('admin')
def delete_backup(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM backups WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if row:
        log_audit(c,a['id'],row['name'],'Eliminación de backup','',current_user()['username'])
        c.execute('DELETE FROM backups WHERE id=?',(id,)); c.commit(); flash('Backup eliminado.')
    c.close(); return redirect(url_for('backups'))

# ============================================================================
#  MAPA DE RED Y DOCUMENTACIÓN TÉCNICA
# ============================================================================
@app.route('/netdocs',methods=['GET','POST'])
@roles_required('admin','editor','viewer')
def netdocs():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Documentación técnica','<div class="alert">Primero crea una empresa desde Configuración → Empresas.</div>')
    if request.method=='POST':
        if current_user()['role']=='viewer': c.close(); flash('Tu perfil es de solo lectura.'); return redirect(url_for('netdocs'))
        t=now(); name=request.form['name'].strip()
        c.execute('INSERT INTO netdocs(company_id,name,device_type,ip_address,vlan,location,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)',(a['id'],name,request.form.get('device_type',''),request.form.get('ip_address',''),request.form.get('vlan',''),request.form.get('location',''),request.form.get('notes',''),t,t))
        log_audit(c,a['id'],name,'Alta de documentación técnica','',current_user()['username'])
        c.commit(); c.close(); flash('Dispositivo documentado.'); return redirect(url_for('netdocs'))
    q=request.args.get('q','').strip()
    rows=c.execute("SELECT * FROM netdocs WHERE company_id=? AND (name LIKE ? OR ip_address LIKE ? OR device_type LIKE ?) ORDER BY device_type,name",(a['id'],f'%{q}%',f'%{q}%',f'%{q}%')).fetchall()
    links=c.execute('''SELECT l.*,d1.name from_name,d2.name to_name FROM netdoc_links l JOIN netdocs d1 ON d1.id=l.from_id JOIN netdocs d2 ON d2.id=l.to_id WHERE l.company_id=? ORDER BY l.created_at DESC''',(a['id'],)).fetchall()
    all_devices=c.execute('SELECT id,name FROM netdocs WHERE company_id=? ORDER BY name',(a['id'],)).fetchall()
    c.close()
    return page('Mapa de red y documentación técnica','''<div class="eyebrow">Gestión IT</div><h1>Documentación técnica</h1><p class="sub">Ficha de dispositivos de red e infraestructura de {{active_company.name}}: IPs, VLANs, ubicaciones y su topología.</p><div class="toolbar"><div></div><a class="btn light" href="{{url_for('netdocs_topology')}}">◈ Ver topología de red</a></div>{% if current_user()['role']!='viewer' %}<div class="card"><h2>Nuevo dispositivo</h2><form method="post"><div class="formgrid"><label>Nombre<input name="name" required placeholder="Ej.: Switch Core Piso 1"></label><label>Tipo<select name="device_type">{% for t in types %}<option>{{t}}</option>{% endfor %}</select></label><label>IP<input name="ip_address" placeholder="192.168.1.1"></label></div><div class="formgrid"><label>VLAN<input name="vlan"></label><label>Ubicación<input name="location"></label><div></div></div><label>Notas<textarea name="notes" placeholder="Credenciales de gestión, puertos, conexiones..."></textarea></label><button class="btn">Guardar</button></form></div>{% endif %}<div class="toolbar"><h2>Dispositivos documentados</h2></div><form class="filter"><label>Buscar por nombre, IP o tipo<input name="q" value="{{q}}"></label><button class="btn">Buscar</button></form><table><thead><tr><th>Nombre</th><th>Tipo</th><th>IP</th><th>VLAN</th><th>Ubicación</th><th>Acciones</th></tr></thead><tbody>{% for r in rows %}<tr><td data-label="Nombre"><b>{{r.name}}</b></td><td data-label="Tipo"><span class="pill">{{r.device_type or 'Otro'}}</span></td><td data-label="IP" class="mono">{{r.ip_address or '—'}}</td><td data-label="VLAN" class="mono">{{r.vlan or '—'}}</td><td data-label="Ubicación">{{r.location or '—'}}</td><td class="actions actions-cell" data-label="Acciones"><a class="btn gray" href="{{url_for('edit_netdoc',id=r.id)}}">Editar</a>{% if current_user()['role']=='admin' %}<a class="btn red" href="{{url_for('delete_netdoc',id=r.id)}}" onclick="return confirm('¿Eliminar este registro?')">Eliminar</a>{% endif %}</td></tr>{% else %}<tr><td colspan="6" class="empty">No hay dispositivos documentados.</td></tr>{% endfor %}</tbody></table>{% if current_user()['role']!='viewer' %}<div class="card" style="margin-top:24px"><h2>Conectar dispositivos</h2><p class="sub" style="margin-bottom:14px">Definí qué dispositivo se conecta con cuál para armar la topología automáticamente.</p><form method="post" action="{{url_for('new_netdoc_link')}}"><div class="formgrid"><label>Desde<select name="from_id" required>{% for d in all_devices %}<option value="{{d.id}}">{{d.name}}</option>{% endfor %}</select></label><label>Hacia<select name="to_id" required>{% for d in all_devices %}<option value="{{d.id}}">{{d.name}}</option>{% endfor %}</select></label><label>Tipo de enlace<select name="label">{% for t in conn_types %}<option>{{t}}</option>{% endfor %}</select></label></div><button class="btn">Guardar conexión</button></form></div>{% endif %}<div class="toolbar"><h2>Conexiones registradas</h2></div><table><thead><tr><th>Desde</th><th>Hacia</th><th>Tipo de enlace</th>{% if current_user()['role']=='admin' %}<th>Acciones</th>{% endif %}</tr></thead><tbody>{% for l in links %}<tr><td data-label="Desde"><b>{{l.from_name}}</b></td><td data-label="Hacia"><b>{{l.to_name}}</b></td><td data-label="Tipo de enlace">{{l.label or '—'}}</td>{% if current_user()['role']=='admin' %}<td class="actions actions-cell" data-label="Acciones"><a class="btn red" href="{{url_for('delete_netdoc_link',id=l.id)}}" onclick="return confirm('¿Eliminar esta conexión?')">Eliminar</a></td>{% endif %}</tr>{% else %}<tr><td colspan="{{4 if current_user()['role']=='admin' else 3}}" class="empty">Todavía no hay conexiones cargadas.</td></tr>{% endfor %}</tbody></table>''',rows=rows,types=DEVICE_TYPES,q=q,links=links,all_devices=all_devices,conn_types=CONNECTION_TYPES)

@app.route('/netdocs/edit/<int:id>',methods=['GET','POST'])
@roles_required('admin','editor')
def edit_netdoc(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM netdocs WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if not row: c.close(); flash('Registro no encontrado.'); return redirect(url_for('netdocs'))
    if request.method=='POST':
        t=now()
        c.execute('UPDATE netdocs SET name=?,device_type=?,ip_address=?,vlan=?,location=?,notes=?,updated_at=? WHERE id=?',(request.form['name'].strip(),request.form.get('device_type',''),request.form.get('ip_address',''),request.form.get('vlan',''),request.form.get('location',''),request.form.get('notes',''),t,id))
        log_audit(c,a['id'],request.form['name'].strip(),'Edición de documentación técnica','',current_user()['username'])
        c.commit(); c.close(); flash('Registro actualizado.'); return redirect(url_for('netdocs'))
    c.close(); return page('Editar dispositivo','''<div class="eyebrow">Gestión IT</div><h1>Editar dispositivo</h1><div class="card"><form method="post"><div class="formgrid"><label>Nombre<input name="name" value="{{row.name}}" required></label><label>Tipo<select name="device_type">{% for t in types %}<option {% if row.device_type==t %}selected{% endif %}>{{t}}</option>{% endfor %}</select></label><label>IP<input name="ip_address" value="{{row.ip_address or ''}}"></label></div><div class="formgrid"><label>VLAN<input name="vlan" value="{{row.vlan or ''}}"></label><label>Ubicación<input name="location" value="{{row.location or ''}}"></label><div></div></div><label>Notas<textarea name="notes">{{row.notes or ''}}</textarea></label><button class="btn">Guardar cambios</button> <a class="btn gray" href="{{url_for('netdocs')}}">Cancelar</a></form></div>''',row=row,types=DEVICE_TYPES)

@app.get('/netdocs/delete/<int:id>')
@roles_required('admin')
def delete_netdoc(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM netdocs WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if row:
        log_audit(c,a['id'],row['name'],'Eliminación de documentación técnica','',current_user()['username'])
        c.execute('DELETE FROM netdocs WHERE id=?',(id,)); c.commit(); flash('Registro eliminado.')
    c.close(); return redirect(url_for('netdocs'))

@app.post('/netdocs/links')
@roles_required('admin','editor')
def new_netdoc_link():
    c=db(); _,a=context(c)
    if not a: c.close(); return redirect(url_for('netdocs'))
    from_id=request.form.get('from_id'); to_id=request.form.get('to_id'); label=request.form.get('label','')
    if not from_id or not to_id or from_id==to_id:
        c.close(); flash('Elegí dos dispositivos distintos para conectar.'); return redirect(url_for('netdocs'))
    d1=c.execute('SELECT name FROM netdocs WHERE id=? AND company_id=?',(from_id,a['id'])).fetchone()
    d2=c.execute('SELECT name FROM netdocs WHERE id=? AND company_id=?',(to_id,a['id'])).fetchone()
    if not d1 or not d2: c.close(); flash('Dispositivo no encontrado.'); return redirect(url_for('netdocs'))
    c.execute('INSERT INTO netdoc_links(company_id,from_id,to_id,label,created_at) VALUES(?,?,?,?,?)',(a['id'],from_id,to_id,label,now()))
    log_audit(c,a['id'],f"{d1['name']} → {d2['name']}",'Alta de conexión de red',label,current_user()['username'])
    c.commit(); c.close(); flash('Conexión agregada.'); return redirect(url_for('netdocs'))

@app.get('/netdocs/links/delete/<int:id>')
@roles_required('admin')
def delete_netdoc_link(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT l.*,d1.name from_name,d2.name to_name FROM netdoc_links l JOIN netdocs d1 ON d1.id=l.from_id JOIN netdocs d2 ON d2.id=l.to_id WHERE l.id=? AND l.company_id=?',(id,a['id'])).fetchone()
    if row:
        log_audit(c,a['id'],f"{row['from_name']} → {row['to_name']}",'Eliminación de conexión de red','',current_user()['username'])
        c.execute('DELETE FROM netdoc_links WHERE id=?',(id,)); c.commit(); flash('Conexión eliminada.')
    c.close(); return redirect(url_for('netdocs'))

@app.get('/netdocs/topology')
@roles_required('admin','editor','viewer')
def netdocs_topology():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Topología de red','<div class="alert">Primero crea una empresa desde Configuración → Empresas.</div>')
    devices=c.execute('SELECT * FROM netdocs WHERE company_id=? ORDER BY name',(a['id'],)).fetchall()
    links=c.execute('SELECT * FROM netdoc_links WHERE company_id=?',(a['id'],)).fetchall()
    c.close()
    node_ids=[d['id'] for d in devices]
    edge_pairs=[(l['from_id'],l['to_id']) for l in links if l['from_id'] in node_ids and l['to_id'] in node_ids]
    pos=compute_layout(node_ids,edge_pairs)
    svg=render_topology_svg(devices,links,pos) if devices else ''
    types_present=sorted({(d['device_type'] or 'Otro') for d in devices})
    return page('Topología de red','''<div class="eyebrow">Gestión IT</div><a class="btn gray small" href="{{url_for('netdocs')}}" style="margin-bottom:10px;display:inline-block">← Documentación técnica</a><h1>Topología de red — {{active_company.name}}</h1><p class="sub">Mapa generado automáticamente a partir de los {{devices|length}} dispositivos y {{links|length}} conexiones cargados. Pasá el mouse sobre cada nodo para ver el detalle.</p>{% if not devices %}<div class="alert">Todavía no hay dispositivos cargados. Agregalos desde <a href="{{url_for('netdocs')}}" style="color:inherit;text-decoration:underline">Documentación técnica</a> y definí sus conexiones para que aparezcan acá.</div>{% else %}<div class="card" style="overflow:auto;padding:10px">{{svg|safe}}</div><div class="legend">{% for t in types_present %}<span class="legend-item"><i style="background:{{colors.get(t,'#8493ad')}}"></i>{{t}}</span>{% endfor %}</div>{% endif %}''',devices=devices,links=links,svg=svg,colors=DEVICE_COLOR,types_present=types_present)

# ============================================================================
#  BASE DE CONOCIMIENTO
# ============================================================================
@app.route('/kb',methods=['GET','POST'])
@roles_required('admin','editor','viewer')
def kb():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Base de conocimiento','<div class="alert">Primero crea una empresa desde Configuración → Empresas.</div>')
    if request.method=='POST':
        if current_user()['role']=='viewer': c.close(); flash('Tu perfil es de solo lectura.'); return redirect(url_for('kb'))
        t=now(); title=request.form['title'].strip()
        c.execute('INSERT INTO kb_articles(company_id,title,category,content,author,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',(a['id'],title,request.form.get('category',''),request.form.get('content',''),current_user()['username'],t,t))
        log_audit(c,a['id'],title,'Alta de artículo','',current_user()['username'])
        c.commit(); c.close(); flash('Artículo publicado.'); return redirect(url_for('kb'))
    q=request.args.get('q','').strip()
    rows=c.execute("SELECT * FROM kb_articles WHERE company_id=? AND (title LIKE ? OR content LIKE ? OR category LIKE ?) ORDER BY updated_at DESC",(a['id'],f'%{q}%',f'%{q}%',f'%{q}%')).fetchall()
    c.close()
    return page('Base de conocimiento','''<div class="eyebrow">Gestión IT</div><h1>Base de conocimiento</h1><p class="sub">Procedimientos, guías y soluciones documentadas para {{active_company.name}}.</p><div class="toolbar"><div></div>{% if current_user()['role']!='viewer' %}<a class="btn" href="{{url_for('new_kb')}}">＋ Nuevo artículo</a>{% endif %}</div><form class="filter" style="grid-template-columns:1fr auto"><label>Buscar por título, contenido o categoría<input name="q" value="{{q}}"></label><button class="btn">Buscar</button></form><div class="cat-grid" style="margin-top:16px">{% for r in rows %}<a class="kb-card" href="{{url_for('kb_view',id=r.id)}}"><div class="cat-card-top"><span class="cat-name">{{r.title}}</span>{% if r.category %}<span class="pill">{{r.category}}</span>{% endif %}</div><p>{{r.content[:140]}}{% if r.content and r.content|length>140 %}…{% endif %}</p><p class="muted" style="margin-top:10px">{{r.author or '—'}} · {{r.updated_at}}</p></a>{% else %}<p class="empty">No hay artículos publicados todavía.</p>{% endfor %}</div>''',rows=rows,q=q)

@app.route('/kb/nuevo',methods=['GET','POST'])
@roles_required('admin','editor')
def new_kb():
    c=db(); _,a=context(c)
    if not a: c.close(); flash('Primero crea una empresa.'); return redirect(url_for('kb'))
    if request.method=='POST':
        t=now(); title=request.form['title'].strip()
        c.execute('INSERT INTO kb_articles(company_id,title,category,content,author,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',(a['id'],title,request.form.get('category',''),request.form.get('content',''),current_user()['username'],t,t))
        log_audit(c,a['id'],title,'Alta de artículo','',current_user()['username'])
        c.commit(); c.close(); flash('Artículo publicado.'); return redirect(url_for('kb'))
    c.close(); return page('Nuevo artículo','''<div class="eyebrow">Gestión IT</div><h1>Nuevo artículo</h1><div class="card"><form method="post"><div class="formgrid"><label>Título<input name="title" required></label><label>Categoría<input name="category" placeholder="Ej.: Redes, Impresoras, Accesos"></label><div></div></div><label>Contenido<textarea name="content" style="min-height:220px" placeholder="Pasos, procedimiento o solución..." required></textarea></label><button class="btn">Publicar</button> <a class="btn gray" href="{{url_for('kb')}}">Cancelar</a></form></div>''')

@app.get('/kb/<int:id>')
@roles_required('admin','editor','viewer')
def kb_view(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM kb_articles WHERE id=? AND company_id=?',(id,a['id'])).fetchone(); c.close()
    if not row: flash('Artículo no encontrado.'); return redirect(url_for('kb'))
    return page(row['title'],'''<div class="eyebrow">Base de conocimiento</div><a class="btn gray small" href="{{url_for('kb')}}" style="margin:10px 0;display:inline-block">← Volver</a><h1>{{row.title}}</h1><p class="sub">{{row.category or 'Sin categoría'}} · {{row.author or '—'}} · actualizado {{row.updated_at}}</p><div class="card"><p style="white-space:pre-wrap;line-height:1.7">{{row.content}}</p></div><div class="actions" style="margin-top:16px">{% if current_user()['role']!='viewer' %}<a class="btn gray" href="{{url_for('edit_kb',id=row.id)}}">Editar</a>{% endif %}{% if current_user()['role']=='admin' %}<a class="btn red" href="{{url_for('delete_kb',id=row.id)}}" onclick="return confirm('¿Eliminar este artículo?')">Eliminar</a>{% endif %}</div>''',row=row)

@app.route('/kb/edit/<int:id>',methods=['GET','POST'])
@roles_required('admin','editor')
def edit_kb(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM kb_articles WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if not row: c.close(); flash('Artículo no encontrado.'); return redirect(url_for('kb'))
    if request.method=='POST':
        t=now()
        c.execute('UPDATE kb_articles SET title=?,category=?,content=?,updated_at=? WHERE id=?',(request.form['title'].strip(),request.form.get('category',''),request.form.get('content',''),t,id))
        log_audit(c,a['id'],request.form['title'].strip(),'Edición de artículo','',current_user()['username'])
        c.commit(); c.close(); flash('Artículo actualizado.'); return redirect(url_for('kb_view',id=id))
    c.close(); return page('Editar artículo','''<div class="eyebrow">Gestión IT</div><h1>Editar artículo</h1><div class="card"><form method="post"><div class="formgrid"><label>Título<input name="title" value="{{row.title}}" required></label><label>Categoría<input name="category" value="{{row.category or ''}}"></label><div></div></div><label>Contenido<textarea name="content" style="min-height:220px" required>{{row.content or ''}}</textarea></label><button class="btn">Guardar cambios</button> <a class="btn gray" href="{{url_for('kb_view',id=row.id)}}">Cancelar</a></form></div>''',row=row)

@app.get('/kb/delete/<int:id>')
@roles_required('admin')
def delete_kb(id):
    c=db(); _,a=context(c)
    row=c.execute('SELECT * FROM kb_articles WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if row:
        log_audit(c,a['id'],row['title'],'Eliminación de artículo','',current_user()['username'])
        c.execute('DELETE FROM kb_articles WHERE id=?',(id,)); c.commit(); flash('Artículo eliminado.')
    c.close(); return redirect(url_for('kb'))

# ============================================================================
#  MESA DE AYUDA Y TICKETS
# ============================================================================
@app.get('/tickets')
@roles_required('admin','editor','viewer')
def tickets():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Mesa de ayuda','<div class="alert">Primero crea una empresa desde Configuración → Empresas.</div>')
    cols={}
    for s in TICKET_STATUSES:
        cols[s]=c.execute('SELECT * FROM tickets WHERE company_id=? AND status=? ORDER BY updated_at DESC',(a['id'],s)).fetchall()
    c.close()
    return page('Mesa de ayuda','''<div class="eyebrow">Operación</div><h1>Mesa de ayuda</h1><p class="sub">Tablero de tickets de soporte de {{active_company.name}}.</p><div class="toolbar"><div></div><div class="actions">{% if current_user()['role']!='viewer' %}<a class="btn" href="{{url_for('new_ticket')}}">＋ Nuevo ticket</a>{% endif %}<a class="btn gray" href="{{url_for('ticket_list')}}">Ver listado</a></div></div><div class="board">{% for s in statuses %}<div class="board-col"><h3>{{s}} <span>{{cols[s]|length}}</span></h3>{% for t in cols[s] %}<a class="ticket-card" href="{{url_for('ticket_detail',id=t.id)}}"><div class="tid">TCK-{{'%04d'|format(t.id)}}</div><div class="ttitle">{{t.title}}</div><div class="tmeta"><span class="pill {{priority_color[t.priority]}}">{{t.priority}}</span><span>{{t.assignee or 'Sin asignar'}}</span></div><div class="progress"><i style="width:{{progress[t.status]}}%;background:linear-gradient(90deg,var(--cyan),var(--blue))"></i></div></a>{% else %}<p class="muted" style="padding:6px 4px">Sin tickets.</p>{% endfor %}</div>{% endfor %}</div>''',cols=cols,statuses=TICKET_STATUSES,priority_color=TICKET_PRIORITY_COLOR,progress=TICKET_PROGRESS)

@app.get('/tickets/list')
@roles_required('admin','editor','viewer')
def ticket_list():
    c=db(); _,a=context(c)
    if not a: c.close(); return redirect(url_for('tickets'))
    q=request.args.get('q','').strip(); status=request.args.get('status',''); priority=request.args.get('priority','')
    sql='SELECT * FROM tickets WHERE company_id=? AND (title LIKE ? OR requester LIKE ? OR assignee LIKE ?)'; args=[a['id'],f'%{q}%',f'%{q}%',f'%{q}%']
    if status: sql+=' AND status=?'; args.append(status)
    if priority: sql+=' AND priority=?'; args.append(priority)
    rows=c.execute(sql+' ORDER BY updated_at DESC',args).fetchall(); c.close()
    return page('Tickets','''<div class="eyebrow">Operación</div><a class="btn gray small" href="{{url_for('tickets')}}" style="margin-bottom:10px;display:inline-block">← Tablero</a><h1>Todos los tickets</h1><p class="sub">Listado completo con filtros por estado y prioridad.</p><div class="toolbar"><form class="filter" style="flex:1"><label>Buscar por título, solicitante o responsable<input name="q" value="{{q}}"></label><label>Estado<select name="status"><option value="">Todos</option>{% for s in statuses %}<option {% if status==s %}selected{% endif %}>{{s}}</option>{% endfor %}</select></label><label>Prioridad<select name="priority"><option value="">Todas</option>{% for p in priorities %}<option {% if priority==p %}selected{% endif %}>{{p}}</option>{% endfor %}</select></label><button class="btn">Buscar</button></form>{% if current_user()['role']!='viewer' %}<a class="btn gray" href="{{url_for('new_ticket')}}">＋ Nuevo</a>{% endif %}</div><table><thead><tr><th>Ticket</th><th>Categoría</th><th>Prioridad</th><th>Estado</th><th>Solicitante</th><th>Responsable</th><th>Actualizado</th></tr></thead><tbody>{% for t in rows %}<tr><td data-label="Ticket"><a class="rowlink" href="{{url_for('ticket_detail',id=t.id)}}"><b>TCK-{{'%04d'|format(t.id)}}</b><br><span class="muted">{{t.title}}</span></a></td><td data-label="Categoría">{{t.category or '—'}}</td><td data-label="Prioridad"><span class="pill {{priority_color[t.priority]}}">{{t.priority}}</span></td><td data-label="Estado"><span class="pill {{status_color[t.status]}}">{{t.status}}</span></td><td data-label="Solicitante">{{t.requester or '—'}}</td><td data-label="Responsable">{{t.assignee or 'Sin asignar'}}</td><td data-label="Actualizado" class="muted">{{t.updated_at}}</td></tr>{% else %}<tr><td colspan="7" class="empty">No hay tickets que coincidan.</td></tr>{% endfor %}</tbody></table>''',rows=rows,q=q,status=status,priority=priority,statuses=TICKET_STATUSES,priorities=TICKET_PRIORITIES,priority_color=TICKET_PRIORITY_COLOR,status_color=TICKET_STATUS_COLOR)

@app.route('/tickets/nuevo',methods=['GET','POST'])
@roles_required('admin','editor')
def new_ticket():
    c=db(); _,a=context(c)
    if not a: c.close(); flash('Primero crea una empresa.'); return redirect(url_for('tickets'))
    if request.method=='POST':
        t=now(); u=current_user()
        c.execute('INSERT INTO tickets(company_id,title,description,category,priority,status,requester,assignee,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)',(a['id'],request.form['title'].strip(),request.form.get('description',''),request.form.get('category',''),request.form.get('priority','Media'),'Abierto',request.form.get('requester','').strip(),request.form.get('assignee','').strip() or None,t,t))
        tid=c.execute('SELECT last_insert_rowid()').fetchone()[0]
        c.execute('INSERT INTO ticket_updates(ticket_id,note,status_to,author,created_at) VALUES(?,?,?,?,?)',(tid,'Ticket creado.','Abierto',u['username'],t))
        log_audit(c,a['id'],request.form['title'].strip(),'Alta de ticket',f"TCK-{tid:04d}",u['username'])
        c.commit(); c.close(); flash('Ticket TCK-%04d creado correctamente.'%tid); return redirect(url_for('ticket_detail',id=tid))
    c.close(); return page('Nuevo ticket','''<div class="eyebrow">Operación</div><a class="btn gray small" href="{{url_for('tickets')}}" style="margin-bottom:10px;display:inline-block">← Tablero</a><h1>Nuevo ticket</h1><p class="sub">Cargá una solicitud de soporte para hacer seguimiento de su avance.</p><div class="card"><form method="post"><label>Título<input name="title" required placeholder="Ej.: No enciende la notebook de Recepción"></label><div class="formgrid"><label>Categoría<select name="category">{% for c in categories %}<option>{{c}}</option>{% endfor %}</select></label><label>Prioridad<select name="priority">{% for p in priorities %}<option {% if p=='Media' %}selected{% endif %}>{{p}}</option>{% endfor %}</select></label><label>Solicitante<input name="requester" placeholder="Nombre / sector"></label></div><label>Descripción<textarea name="description"></textarea></label><label>Asignar a (opcional)<input name="assignee" placeholder="Ej.: Soporte IT"></label><button class="btn">Crear ticket</button></form></div>''',categories=TICKET_CATEGORIES,priorities=TICKET_PRIORITIES)

@app.get('/tickets/<int:id>')
@roles_required('admin','editor','viewer')
def ticket_detail(id):
    c=db(); _,a=context(c)
    t=c.execute('SELECT * FROM tickets WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if not t: c.close(); flash('Ticket no encontrado.'); return redirect(url_for('ticket_list'))
    updates=c.execute('SELECT * FROM ticket_updates WHERE ticket_id=? ORDER BY created_at DESC, id DESC',(id,)).fetchall()
    c.close()
    return page('TCK-%04d'%t['id'],'''<div class="eyebrow">Mesa de ayuda</div><a class="btn gray small" href="{{url_for('tickets')}}" style="margin-bottom:10px;display:inline-block">← Tablero</a><h1>TCK-{{'%04d'|format(t.id)}} · {{t.title}}</h1><p class="sub">Creado el {{t.created_at}} · Última actualización {{t.updated_at}}</p><div style="display:grid;grid-template-columns:2fr 1fr;gap:20px" class="formgrid"><div><div class="card"><h2>Descripción</h2><p style="line-height:1.6">{{t.description or 'Sin descripción.'}}</p></div>{% if current_user()['role']!='viewer' %}<div class="card" style="margin-top:16px"><h2>Actualizar avance</h2><form method="post" action="{{url_for('update_ticket',id=t.id)}}"><div class="formgrid"><label>Nuevo estado<select name="status">{% for s in statuses %}<option {% if t.status==s %}selected{% endif %}>{{s}}</option>{% endfor %}</select></label><label>Responsable<input name="assignee" value="{{t.assignee or ''}}"></label><div></div></div><label>Nota / comentario<textarea name="note" required></textarea></label><button class="btn">Guardar avance</button></form></div>{% endif %}<div class="card" style="margin-top:16px"><h2>Historial</h2><div class="timeline">{% for u in updates %}<div class="entry"><div class="tdot"></div><div><b>{{u.status_to}}</b> <span class="muted">— {{u.note}}</span><div class="tmeta">{{u.author or 'Usuario'}} · {{u.created_at}}</div></div></div>{% else %}<p class="muted">Sin actualizaciones todavía.</p>{% endfor %}</div></div></div><div><div class="card"><h2>Detalle</h2><p class="muted" style="margin:0 0 4px">Estado actual</p><span class="pill {{status_color[t.status]}}">{{t.status}}</span><div class="progress"><i style="width:{{progress[t.status]}}%;background:linear-gradient(90deg,var(--cyan),var(--blue))"></i></div><p class="muted" style="margin:16px 0 4px">Prioridad</p><span class="pill {{priority_color[t.priority]}}">{{t.priority}}</span><p class="muted" style="margin:16px 0 4px">Categoría</p><span>{{t.category or '—'}}</span><p class="muted" style="margin:16px 0 4px">Solicitante</p><span>{{t.requester or '—'}}</span><p class="muted" style="margin:16px 0 4px">Responsable</p><span>{{t.assignee or 'Sin asignar'}}</span></div></div></div>''',t=t,updates=updates,statuses=TICKET_STATUSES,status_color=TICKET_STATUS_COLOR,priority_color=TICKET_PRIORITY_COLOR,progress=TICKET_PROGRESS)

@app.post('/tickets/<int:id>/update')
@roles_required('admin','editor')
def update_ticket(id):
    c=db(); _,a=context(c)
    t=c.execute('SELECT * FROM tickets WHERE id=? AND company_id=?',(id,a['id'])).fetchone()
    if not t: c.close(); flash('Ticket no encontrado.'); return redirect(url_for('ticket_list'))
    status=request.form.get('status',t['status']); note=request.form.get('note','').strip(); assignee=request.form.get('assignee','').strip() or None; tt=now(); u=current_user()
    c.execute('UPDATE tickets SET status=?,assignee=?,updated_at=? WHERE id=?',(status,assignee,tt,id))
    c.execute('INSERT INTO ticket_updates(ticket_id,note,status_to,author,created_at) VALUES(?,?,?,?,?)',(id,note,status,u['username'],tt))
    log_audit(c,a['id'],t['title'],'Actualización de ticket',f"TCK-{id:04d} → {status}",u['username'])
    c.commit(); c.close(); flash('Avance registrado.'); return redirect(url_for('ticket_detail',id=id))

# ============================================================================
#  SEGURIDAD Y AUDITORÍA AVANZADA
# ============================================================================
@app.get('/security')
@roles_required('admin')
def security():
    c=db()
    logins=c.execute('SELECT * FROM login_audit ORDER BY created_at DESC LIMIT 100').fetchall()
    users_rows=c.execute('SELECT username,role,active,last_login,last_login_ip FROM users ORDER BY username').fetchall()
    fails_24h=c.execute("SELECT COUNT(*) FROM login_audit WHERE success=0 AND created_at>=datetime('now','-1 day')").fetchone()[0]
    c.close()
    return page('Seguridad','''<div class="eyebrow">Configuración</div><h1>Seguridad y auditoría avanzada</h1><p class="sub">Accesos al sistema, intentos de inicio de sesión y último acceso por usuario.</p><div class="grid" style="grid-template-columns:repeat(3,1fr)"><div class="card"><span class="label">Intentos fallidos (24 h)</span><div class="metric red">{{fails_24h}}</div></div><div class="card"><span class="label">Usuarios registrados</span><div class="metric blue">{{users_rows|length}}</div></div><div class="card"><span class="label">Registros de acceso</span><div class="metric green">{{logins|length}}</div></div></div><div class="toolbar"><h2>Último acceso por usuario</h2></div><table><thead><tr><th>Usuario</th><th>Perfil</th><th>Estado</th><th>Último acceso</th><th>IP</th></tr></thead><tbody>{% for u in users_rows %}<tr><td data-label="Usuario"><b>{{u.username}}</b></td><td data-label="Perfil">{{u.role}}</td><td data-label="Estado">{{'Activo' if u.active else 'Inactivo'}}</td><td data-label="Último acceso" class="mono">{{u.last_login or 'Nunca'}}</td><td data-label="IP" class="mono">{{u.last_login_ip or '—'}}</td></tr>{% endfor %}</tbody></table><div class="toolbar"><h2>Intentos de inicio de sesión recientes</h2></div><table><thead><tr><th>Fecha</th><th>Usuario</th><th>Resultado</th><th>IP</th></tr></thead><tbody>{% for l in logins %}<tr><td data-label="Fecha" class="mono">{{l.created_at}}</td><td data-label="Usuario">{{l.username or '—'}}</td><td data-label="Resultado"><span class="pill {{'green' if l.success else 'red'}}">{{'Exitoso' if l.success else 'Fallido'}}</span></td><td data-label="IP" class="mono">{{l.ip or '—'}}</td></tr>{% else %}<tr><td colspan="4" class="empty">Sin registros todavía.</td></tr>{% endfor %}</tbody></table>''',logins=logins,users_rows=users_rows,fails_24h=fails_24h)

# ============================================================================
#  REPORTES Y PANEL GERENCIAL
# ============================================================================
@app.get('/reports')
@roles_required('admin','editor','viewer')
def reports():
    c=db(); _,a=context(c)
    if not a: c.close(); return page('Panel gerencial','<div class="alert">Primero crea una empresa desde Configuración → Empresas.</div>')
    from datetime import timedelta
    today=datetime.now().strftime('%Y-%m-%d'); soon=(datetime.now()+timedelta(days=30)).strftime('%Y-%m-%d')
    inv=c.execute('SELECT COUNT(*) items,COALESCE(SUM(quantity),0) units,COALESCE(SUM(CASE WHEN quantity<=min_quantity THEN 1 ELSE 0 END),0) low FROM items WHERE company_id=?',(a['id'],)).fetchone()
    tk_open=c.execute("SELECT COUNT(*) FROM tickets WHERE company_id=? AND status NOT IN ('Resuelto','Cerrado')",(a['id'],)).fetchone()[0]
    maint_overdue=c.execute("SELECT * FROM maintenance WHERE company_id=? AND status!='Realizado' AND next_due IS NOT NULL AND next_due<? ORDER BY next_due",(a['id'],today)).fetchall()
    lic_expiring=c.execute("SELECT * FROM licenses WHERE company_id=? AND expiry_date IS NOT NULL AND expiry_date<=? ORDER BY expiry_date",(a['id'],soon)).fetchall()
    war_expiring=c.execute("SELECT * FROM items WHERE company_id=? AND warranty_expiry IS NOT NULL AND warranty_expiry<=? ORDER BY warranty_expiry",(a['id'],soon)).fetchall()
    backups_bad=c.execute("SELECT * FROM backups WHERE company_id=? AND status!='OK'",(a['id'],)).fetchall()
    servers_count=c.execute('SELECT COUNT(*) FROM servers WHERE company_id=?',(a['id'],)).fetchone()[0]
    c.close()
    return page('Panel gerencial','''<div class="eyebrow">Reportes</div><h1>Panel gerencial</h1><p class="sub">Resumen ejecutivo de {{active_company.name}} a la fecha de hoy.</p><div class="grid"><div class="card"><span class="label">Insumos / unidades</span><div class="metric blue">{{inv.items}}</div><p class="muted" style="margin-top:6px">{{inv.units}} unidades en stock</p></div><div class="card"><span class="label">Alertas de stock</span><div class="metric red">{{inv.low}}</div></div><div class="card"><span class="label">Tickets abiertos</span><div class="metric amber">{{tk_open}}</div></div><div class="card"><span class="label">Servidores</span><div class="metric green">{{servers_count}}</div></div></div><div class="charts" style="margin-top:17px"><div class="card"><h2>Mantenimientos vencidos ({{maint_overdue|length}})</h2>{% for m in maint_overdue %}<p><b>{{m.title}}</b><span class="muted" style="float:right">vencía {{m.next_due}}</span></p>{% else %}<p class="empty">Sin mantenimientos vencidos.</p>{% endfor %}</div><div class="card"><h2>Licencias por vencer ({{lic_expiring|length}})</h2>{% for l in lic_expiring %}<p><b>{{l.name}}</b><span class="muted" style="float:right">{{l.expiry_date}}</span></p>{% else %}<p class="empty">Sin licencias próximas a vencer.</p>{% endfor %}</div><div class="card"><h2>Garantías por vencer ({{war_expiring|length}})</h2>{% for w in war_expiring %}<p><b>{{w.name}}</b><span class="muted" style="float:right">{{w.warranty_expiry}}</span></p>{% else %}<p class="empty">Sin garantías próximas a vencer.</p>{% endfor %}</div><div class="card"><h2>Backups con problemas ({{backups_bad|length}})</h2>{% for b in backups_bad %}<p><b>{{b.name}}</b><span class="muted" style="float:right"><span class="pill {% if b.status=='Atrasado' %}amber{% else %}red{% endif %}">{{b.status}}</span></span></p>{% else %}<p class="empty">Todos los backups están al día.</p>{% endfor %}</div></div>''',inv=inv,tk_open=tk_open,maint_overdue=maint_overdue,lic_expiring=lic_expiring,war_expiring=war_expiring,backups_bad=backups_bad,servers_count=servers_count)

if __name__=='__main__':
    init_db(); print('Core IT disponible en http://192.168.1.66:5000'); app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
