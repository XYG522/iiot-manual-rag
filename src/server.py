from config import DATA_ROOT
"""仅本机服务。使用现有 .vector 环境。"""
from pathlib import Path
import os,sys,time,json,re,webbrowser
from normalize import compact, normalize
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent
P=DATA_ROOT
C=P/'05_项目代码'
F=P/'06_实验结果/本地实验/冻结版本'
CORE=ROOT
PDF=sorted((P/'03_设备手册').glob('*.pdf'))
HOST='127.0.0.1'
CLOUD='--cloud' in sys.argv
PORT=18634 if CLOUD else 18633
KEY=None
URL=f'http://{HOST}:{PORT}'
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
os.environ.pop('DEEPSEEK_API_KEY',None)
sys.path.insert(0,str(CORE))

def offline(event,args):
 if not CLOUD and event=='socket.connect' and (not isinstance(args[1],tuple) or args[1][0]!=HOST):
  raise RuntimeError('禁止外部连接')
sys.addaudithook(offline)
clock=time.perf_counter
def init():
 global q,e,b,aliases,docs,session
 import gateway
 session=gateway.Session((lambda payload:gateway.a.request(payload,KEY)) if KEY else None)
 import query as q
 import bge_dense_v1 as b
 e=q.e
 docs=json.loads((ROOT/'docs.json').read_text())
 if len(docs)!=len(e.docs):raise ValueError('语料数量不同')
 for i,(f,p,n,k,t) in enumerate(docs,1):
  row=e.docs[i]
  if [PDF[f].name,p,k,t]!=[str(x) for x in row[1:5]]:raise ValueError('语料版本不一致')
 aliases={}
 for m in filter(None,e.models):
  for code in sorted(e.codes[m]|q.param_index(m)):
   aliases.setdefault(compact(code),set()).add((m,code))
 b.embed(b.tok(['变频器'])['input_ids'])
 list(e.tokenize('变频器'))
def search(text,model=''):
 start=clock()
 normalized=normalize(text,model,e.models,aliases)
 trace=[]
 m,t,ask=q.route(normalized,model or None,trace)
 result=dict(input=text,normalized=normalized,model=m,query=t,ask=ask,changes=trace,rows=[])
 if not ask:
  v=b.embed(b.tok([t])['input_ids'])[0]
  tag,_,_,res=e.rank(m,t,v)
  h=q.reorder(m,t,tag,res['联合'][0])
  result.update(intent=tag,rows=[dict(index=int(i)-1,book=e.docs[i][1],page=str(e.docs[i][2]),part=str(e.docs[i][3]),text=e.docs[i][4]) for i in h[:5]])
 result['ms']=round((clock()-start)*1000,2)
 return session.prepare(result)
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def setup(self):
  super().setup();self.connection.settimeout(12)
 def reply(self,obj,status=200,kind='application/json; charset=utf-8'):
  data=obj if isinstance(obj,bytes) else json.dumps(obj,ensure_ascii=False).encode()
  self.send_response(status)
  self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)))
  self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
  self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','no-referrer')
  self.end_headers();self.wfile.write(data)
 def allowed(self):
  return self.headers.get('Host')==f'{HOST}:{PORT}' and self.headers.get('Origin',URL)==URL
 def do_GET(self):
  if not self.allowed():return self.reply({},403)
  path=urlsplit(self.path).path
  if path=='/':return self.reply((ROOT/'手册工作台.html').read_bytes(),kind='text/html; charset=utf-8')
  if path=='/health':return self.reply({'ready':True,'docs':len(docs),'cloud':bool(KEY)})
  if re.fullmatch('/manual/[0-4]',path):return self.reply(PDF[int(path[-1])].read_bytes(),kind='application/pdf')
  self.reply({},404)
 def do_POST(self):
  if not self.allowed():return self.reply({},403)
  if self.path not in ('/search','/answer'):return self.reply({},404)
  try:
   length=int(self.headers.get('Content-Length',0))
   if not 0<length<=4096 or self.headers.get_content_type()!='application/json':raise ValueError
   d=json.loads(self.rfile.read(length))
   if not isinstance(d,dict):raise ValueError
   if self.path=='/answer':
    if self.headers.get('Origin')!=URL or d.get('confirmed') is not True:return self.reply({},403)
    if not KEY:return self.reply({'message':'未启用付费功能。'},403)
    if not isinstance(d.get('ticket'),str):raise ValueError
    try:result=pool.submit(session.consume,d['ticket']).result(timeout=65)
    except Exception:return self.reply({'message':'请求状态未知，请先查账，勿重复提交。'},503)
    return self.reply(result,200 if result['status']!='expired' else 409)
   t=d['question'].strip();m=d.get('model','')
   if not 1<=len(t)<=300 or not isinstance(m,str) or (m and m not in e.models):raise ValueError
  except (ValueError,KeyError,TypeError,AttributeError):
   return self.reply({'error':'请核对型号，输入1至300字的问题。'},400)
  try:result=pool.submit(search,t,m).result(timeout=45)
  except Exception as exc:
   print('检索异常',type(exc).__name__,flush=True)
   return self.reply({'error':'检索暂不可用，请稍后重试或使用原文查找。'},503)
  self.reply(result)
if __name__=='__main__':
 if not __debug__:raise RuntimeError
 if CLOUD:
  import getpass,warnings
  if not sys.stdin.isatty():raise SystemExit('需要本机交互终端')
  warnings.simplefilter('error',getpass.GetPassWarning)
  KEY=getpass.getpass('可选付费模式，网页逐题确认。输入 DeepSeek 密钥，留空退出：').strip()
  if not KEY.startswith('sk-') or not KEY.isascii() or not KEY.isprintable() or any(c.isspace() for c in KEY):raise SystemExit('已退出，未发出请求')

 with ThreadingHTTPServer((HOST,PORT),Handler) as server,ThreadPoolExecutor(max_workers=1) as pool:
  print('正在载入本地检索模型，请稍候……',flush=True)
  pool.submit(init).result()
  print('已就绪',URL,'关闭服务请按 Control+C',flush=True)
  if '--open' in sys.argv:webbrowser.open(URL)
  try:server.serve_forever()
  except KeyboardInterrupt:pass
