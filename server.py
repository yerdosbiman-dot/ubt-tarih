from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json,sqlite3,secrets,os,time,hmac
os.chdir(Path(__file__).resolve().parent)
keys=json.loads(Path('keys.json').read_text()); tokens={}; failures={}
password=os.environ.get('TEACHER_PASSWORD','2025')
with sqlite3.connect('results.sqlite') as db: db.execute('CREATE TABLE IF NOT EXISTS results(id TEXT PRIMARY KEY, data TEXT)')
class Handler(BaseHTTPRequestHandler):
 def reply(self,status,data):
  b=json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
 def do_GET(self):
  if self.path.split('?')[0] in ('/', '/index.html')::
   self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(Path('index.html').read_bytes())
  elif self.path=='/api/results':
   if tokens.get(self.headers.get('Authorization','').removeprefix('Bearer '),0)<time.time():return self.reply(401,{})
   with sqlite3.connect('results.sqlite') as db: self.reply(200,[json.loads(x[0]) for x in db.execute('SELECT data FROM results')])
  else:self.reply(404,{})
 def do_POST(self):
  try:
   n=int(self.headers.get('Content-Length',0));assert 0<n<20000;r=json.loads(self.rfile.read(n))
   if self.path=='/api/login':
    ip=self.client_address[0];recent=[t for t in failures.get(ip,[]) if time.time()-t<300];failures[ip]=recent
    if len(recent)>=5:return self.reply(429,{})
    if not hmac.compare_digest(str(r.get('password','')),password):recent.append(time.time());return self.reply(401,{})
    token=secrets.token_urlsafe(32);tokens[token]=time.time()+3600;return self.reply(200,{'token':token})
   if self.path!='/api/submit':return self.reply(404,{})
   k=keys[str(int(r['variant']))];a=r['answers'];assert isinstance(a,dict);wrong=[i+1 for i,v in enumerate(k) if a.get(str(i))!=v];now=int(time.time()*1000)
   out=dict(id=str(r['id'])[:100],name=str(r['name'])[:150],cls=str(r.get('cls',''))[:30],variant=int(r['variant']),score=20-len(wrong),wrong=wrong,finished=now,seconds=max(0,min(600,int(r['seconds']))));assert out['name'].strip()
   with sqlite3.connect('results.sqlite') as db:db.execute('INSERT OR IGNORE INTO results VALUES (?,?)',(out['id'],json.dumps(out,ensure_ascii=False)))
   self.reply(200,{'ok':True})
  except Exception:self.reply(400,{'error':'Invalid request'})
if __name__=='__main__':ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8000'))),Handler).serve_forever()
