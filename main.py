from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
from decimal import Decimal
import sqlite3, hashlib, secrets, os
DB=os.path.join(os.path.dirname(__file__),'shop.db')
app=FastAPI(title='NovaCart 跨境电商 API',version='1.0.0')
app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_methods=['*'],allow_headers=['*'])
def conn():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
 c=conn(); c.executescript('''
 CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password TEXT,name TEXT,role TEXT DEFAULT 'user',token TEXT);
 CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,name TEXT,category TEXT,description TEXT,price TEXT,old_price TEXT,image TEXT,stock INTEGER,status TEXT DEFAULT 'active',rating REAL DEFAULT 4.8);
 CREATE TABLE IF NOT EXISTS cart(id INTEGER PRIMARY KEY,user_id INTEGER,product_id INTEGER,qty INTEGER,UNIQUE(user_id,product_id));
 CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,order_no TEXT,user_id INTEGER,status TEXT,total TEXT,address TEXT,created_at TEXT,tracking TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS order_items(id INTEGER PRIMARY KEY,order_id INTEGER,product_id INTEGER,name TEXT,price TEXT,qty INTEGER,image TEXT);
 CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY,action TEXT,detail TEXT,created_at TEXT);
 ''')
 if not c.execute('select 1 from products').fetchone():
  rows=[('Aurora 智能降噪耳机','电子产品','沉浸式空间音频，40小时续航，全球联保。','129.00','169.00','🎧',42,'active',4.9),('Nordic 极简机械腕表','时尚配饰','蓝宝石镜面，日本石英机芯，防水50米。','89.00','119.00','⌚',18,'active',4.8),('Terra 旅行咖啡套装','生活方式','便携手冲器具，食品级材质，轻松开启旅途咖啡。','49.00','69.00','☕',64,'active',4.7),('Lumi 智能氛围灯','家居生活','1600万色彩，支持语音控制和定时场景。','59.00','79.00','💡',31,'active',4.9),('Nomad 城市通勤背包','户外旅行','防泼水面料，独立电脑仓，人体工学背负。','79.00','99.00','🎒',26,'active',4.8),('Pure 音波电动牙刷','个护健康','五档洁齿模式，90天超长续航。','39.00','55.00','🪥',73,'active',4.6)]
  c.executemany('insert into products(name,category,description,price,old_price,image,stock,status,rating) values(?,?,?,?,?,?,?,?,?)',rows)
 if not c.execute("select 1 from users where email='admin@novacart.com'").fetchone(): c.execute('insert into users(email,password,name,role,token) values(?,?,?,?,?)',('admin@novacart.com',hashlib.sha256(b'admin123').hexdigest(),'管理员','admin','admin-demo-token'))
 c.commit(); c.close()
init()
def user(auth):
 if not auth: return None
 t=auth.replace('Bearer ',''); c=conn(); u=c.execute('select * from users where token=?',(t,)).fetchone(); c.close(); return u
class Auth(BaseModel): email:str; password:str; name:Optional[str]=None
class CartIn(BaseModel): product_id:int; qty:int=1
class OrderIn(BaseModel): address:str
class ProductIn(BaseModel): name:str; category:str; description:str=''; price:str; old_price:str=''; image:str='📦'; stock:int=0; status:str='active'
@app.get('/api/health')
def health(): return {'status':'ok','service':'NovaCart API','docs':'/docs','time':datetime.now(timezone.utc).isoformat()}
@app.get('/api/products')
def products(q:str='',category:str=''):
 c=conn(); sql="select * from products where status='active'"; p=[]
 if q: sql+=' and (name like ? or description like ?)'; p += [f'%{q}%',f'%{q}%']
 if category: sql+=' and category=?'; p.append(category)
 r=[dict(x) for x in c.execute(sql,p)]; c.close(); return r
@app.get('/api/products/{pid}')
def product(pid:int):
 c=conn(); r=c.execute('select * from products where id=?',(pid,)).fetchone(); c.close()
 if not r: raise HTTPException(404,'商品不存在')
 return dict(r)
@app.post('/api/auth/register')
def register(x:Auth):
 c=conn(); token=secrets.token_urlsafe(24)
 try: c.execute('insert into users(email,password,name,token) values(?,?,?,?)',(x.email,hashlib.sha256(x.password.encode()).hexdigest(),x.name or x.email.split('@')[0],token)); c.commit()
 except: raise HTTPException(400,'邮箱已注册')
 u=c.execute('select id,email,name,role,token from users where email=?',(x.email,)).fetchone(); c.close(); return dict(u)
@app.post('/api/auth/login')
def login(x:Auth):
 c=conn(); u=c.execute('select id,email,name,role,token from users where email=? and password=?',(x.email,hashlib.sha256(x.password.encode()).hexdigest())).fetchone(); c.close()
 if not u: raise HTTPException(401,'邮箱或密码错误')
 return dict(u)
@app.get('/api/cart')
def getcart(authorization:Optional[str]=Header(None)):
 u=user(authorization)
 if not u: raise HTTPException(401,'请先登录')
 c=conn(); r=[dict(x) for x in c.execute('select cart.id cart_id,cart.qty,products.* from cart join products on products.id=cart.product_id where user_id=?',(u['id'],))]; c.close(); return r
@app.post('/api/cart')
def addcart(x:CartIn,authorization:Optional[str]=Header(None)):
 u=user(authorization)
 if not u: raise HTTPException(401,'请先登录')
 c=conn(); p=c.execute('select * from products where id=? and status="active"',(x.product_id,)).fetchone()
 if not p or x.qty<1 or x.qty>p['stock']: raise HTTPException(400,'库存不足')
 c.execute('insert into cart(user_id,product_id,qty) values(?,?,?) on conflict(user_id,product_id) do update set qty=min(qty+excluded.qty,?)',(u['id'],x.product_id,x.qty,p['stock'])); c.commit(); c.close(); return {'ok':True}
@app.delete('/api/cart/{pid}')
def delcart(pid:int,authorization:Optional[str]=Header(None)):
 u=user(authorization); c=conn(); c.execute('delete from cart where user_id=? and product_id=?',(u['id'],pid)); c.commit(); c.close(); return {'ok':True}
@app.post('/api/orders')
def order(x:OrderIn,authorization:Optional[str]=Header(None)):
 u=user(authorization)
 if not u: raise HTTPException(401,'请先登录')
 c=conn(); items=c.execute('select cart.qty,products.* from cart join products on products.id=cart.product_id where user_id=?',(u['id'],)).fetchall()
 if not items: raise HTTPException(400,'购物车为空')
 for i in items:
  if i['qty']>i['stock']: raise HTTPException(400,f"{i['name']} 库存不足")
 total=sum(Decimal(i['price'])*i['qty'] for i in items); no='NC'+datetime.now().strftime('%Y%m%d%H%M%S')+str(secrets.randbelow(90)+10)
 cur=c.execute('insert into orders(order_no,user_id,status,total,address,created_at) values(?,?,?,?,?,?)',(no,u['id'],'待支付',str(total),x.address,datetime.now(timezone.utc).isoformat())); oid=cur.lastrowid
 for i in items:
  c.execute('insert into order_items(order_id,product_id,name,price,qty,image) values(?,?,?,?,?,?)',(oid,i['id'],i['name'],i['price'],i['qty'],i['image'])); c.execute('update products set stock=stock-? where id=?',(i['qty'],i['id']))
 c.execute('delete from cart where user_id=?',(u['id'],)); c.commit(); c.close(); return {'id':oid,'order_no':no,'total':str(total)}
@app.get('/api/orders')
def orders(authorization:Optional[str]=Header(None)):
 u=user(authorization)
 if not u: raise HTTPException(401,'请先登录')
 c=conn(); rs=c.execute('select * from orders where user_id=? order by id desc',(u['id'],)).fetchall(); out=[]
 for r in rs: d=dict(r); d['items']=[dict(x) for x in c.execute('select * from order_items where order_id=?',(r['id'],))]; out.append(d)
 c.close(); return out
@app.post('/api/orders/{oid}/pay')
def pay(oid:int,authorization:Optional[str]=Header(None)):
 u=user(authorization); c=conn(); c.execute("update orders set status='待发货' where id=? and user_id=? and status='待支付'",(oid,u['id'])); c.commit(); c.close(); return {'ok':True}
@app.get('/api/admin/stats')
def stats(authorization:Optional[str]=Header(None)):
 u=user(authorization)
 if not u or u['role']!='admin': raise HTTPException(403,'无权限')
 c=conn(); r={'products':c.execute('select count(*) from products').fetchone()[0],'orders':c.execute('select count(*) from orders').fetchone()[0],'users':c.execute('select count(*) from users').fetchone()[0],'sales':c.execute("select coalesce(sum(cast(total as real)),0) from orders where status!='待支付'").fetchone()[0]}; c.close(); return r
@app.get('/api/admin/orders')
def aorders(authorization:Optional[str]=Header(None)):
 u=user(authorization)
 if not u or u['role']!='admin': raise HTTPException(403,'无权限')
 c=conn(); r=[dict(x) for x in c.execute('select orders.*,users.email from orders join users on users.id=orders.user_id order by orders.id desc')]; c.close(); return r
@app.post('/api/admin/orders/{oid}/ship')
def ship(oid:int,authorization:Optional[str]=Header(None)):
 u=user(authorization)
 if not u or u['role']!='admin': raise HTTPException(403,'无权限')
 c=conn(); c.execute("update orders set status='已发货',tracking=? where id=?",('SF'+str(100000000+oid),oid)); c.execute('insert into logs(action,detail,created_at) values(?,?,?)',('SHIP',str(oid),datetime.now(timezone.utc).isoformat())); c.commit(); c.close(); return {'ok':True}

# 生产环境由 FastAPI 同域托管前端构建产物；必须放在全部 API 路由之后。
STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static')
if os.path.isdir(STATIC_DIR):
 app.mount('/', StaticFiles(directory=STATIC_DIR, html=True), name='storefront')
