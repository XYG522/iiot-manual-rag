"""交互问答。输入来自服务器检索，不接受客户端自报的证据。"""
from collections import OrderedDict
import time,secrets,json,re
import answer as a
q=a.q
e=a.e
def select(r):
 if r['ask']:return []
 m,t=r['model'],r['query']
 codes=e.words(t)&e.codes[m]
 params=q.params(t)
 eligible=[]
 for x in r['rows'][:5]:
  model,f,p,k,text,_=e.docs[x['index']+1]
  if model!=m or codes-e.words(text) or params-q.params(text) or len(text)>4000:continue
  eligible.append((x['index'],(f,p,e.pages[f,p],k,text)))
 return eligible
def validate(response,rows,question):
 rendered=a.validate(response,rows,question)
 items=json.loads(response['choices'][0]['message']['content'])['items']
 quotes={}
 for it in items:
  bucket=quotes.setdefault(it['id'],[])
  if it['quote'] not in bucket:bucket.append(it['quote'])
 # 从冻结核验器的显示文本中分离来源，保留核验器合并后的陈述。
 first=min(quotes)
 claims,sep,_=rendered.partition(f'\n\n[{first}] '+a.source(rows[first-1])+'\n')
 if not sep:raise ValueError
 return dict(status='ok',text=claims,quotes=quotes)
def answer(question,rows,send):
 start=time.perf_counter()
 try:
  response=send(a.payload(question,rows))
 except Exception as ex:
  reason=str(ex) if re.fullmatch(r'DeepSeek HTTP \d{3}',str(ex)) else '连接或响应异常'
  return dict(status='error',message=reason+'，请核对下方原文。未自动重试。')
 try:result=validate(response,rows,question)
 except a.Unsupported as ex:result=dict(status='fallback',message=str(ex)+'，仅显示手册原文。')
 except Exception:result=dict(status='fallback',message='返回格式异常或输出中断，仅显示手册原文。')
 result['ms']=round((time.perf_counter()-start)*1000,2)
 result['tokens']=(response.get('usage') or {}).get('total_tokens') if isinstance(response,dict) and isinstance(response.get('usage'),dict) else None
 return result
class Session:
 def __init__(self,send=None):
  self.send=send
  self.pending=OrderedDict()
 def prune(self):
  while self.pending and next(iter(self.pending.values()))[0]<=time.monotonic():self.pending.popitem(last=False)
 def prepare(self,r):
  self.prune()
  selected=select(r)
  question=r['normalized']
  if selected and r['model'].upper() not in question.upper():question=r['model']+'，'+question
  r.update(cloud=self.send is not None,eligible=[i for i,_ in selected],question=question)
  if self.send and selected:
   token=secrets.token_urlsafe(24)
   self.pending[token]=(time.monotonic()+300,question,[row for _,row in selected])
   if len(self.pending)>64:self.pending.popitem(last=False)
   r['ticket']=token
  return r
 def consume(self,token):
  self.prune()
  if not self.send:return {'status':'disabled','message':'当前仅启用本地检索。'}
  job=self.pending.pop(token,None)
  if not job:return {'status':'expired','message':'该次请求已使用或过期，请重新检索。'}
  return answer(job[1],job[2],self.send)
