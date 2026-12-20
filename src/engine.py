from config import DATA_ROOT
"""Python 3.12 + jieba. 不读留出题。"""
import csv,json,math,re,sqlite3,sys,hashlib,collections,unicodedata,os
from pathlib import Path
import jieba
P=DATA_ROOT;D=P/'04_数据集'
I=D/'检索索引'
old=False
if old and '--build' in sys.argv:raise ValueError('保护旧索引')
db=I/('bm25_v1.sqlite' if old else 'bm25_v2.sqlite');source=D/('清洗语料/passages_v2.jsonl' if old else '清洗语料/passages_v3.jsonl')
R=P/'06_实验结果/双路开发_v1'
Q=D/'评测集/首轮草稿'
def csvread(p):return list(csv.reader(p.open(encoding='utf-8-sig')))[1:]
def save(p,h,rows):
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(h);w.writerows(rows)
stop=set('的 了 是 时 会 里 和 有 吗 哪种 对应 什么 哪个 怎么 一下 想 查 想查 代码 叫 出现 报 报警 显示 手册 含义 理解 表示 用 面板'.split())
def tokenize(s):
 for t in re.findall(r'[a-zA-Z0-9]+(?:[.\-/][a-zA-Z0-9]+)*|[一-鿿]+',unicodedata.normalize('NFKC',s)):
  if t.isascii():yield t.lower()
  else:
   for w in jieba.cut(t,HMM=False):
    if w not in stop:yield w
con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)
assert con.execute('select hash from meta').fetchone()[0]==hashlib.sha256(source.read_bytes()).hexdigest()
docs={r[0]:r[1:] for r in con.execute('select * from docs')}
N=len(docs);avg=sum(d[-1] for d in docs.values())/N
print(N,con.execute('select count(distinct term) from postings').fetchone(),avg)
def retrieve(model,s):
 scores=collections.defaultdict(float)
 for t in dict.fromkeys(tokenize(s)):
  a=con.execute('select id,tf from postings where term=?',(t,)).fetchall()
  idf=math.log(1+(N-len(a)+0.5)/(len(a)+0.5))
  for i,tf in a:
   if model is None or docs[i][0]==model:
    scores[i]+=idf*tf*2.5/(tf+1.5*(.25+.75*docs[i][-1]/avg))
 return sorted(scores,key=lambda i:(-scores[i],i)),scores
pages={(f,int(n)):v for f,n,v in csvread(D/"清洗语料/手册双页码对照.csv")}
rules=list(csv.reader(Path(__file__).with_name('受限规则.tsv').open(),delimiter='\t'))[1:]
aliases=csvread(D/'术语词典/第二版/别名试填.csv')
def rewrite(m,s):
 if re.search(r'没有|并非|不是|未发生|还是|或者|并未',s):return s
 out=s
 for model,a,b,ctx,_ in rules:
  if model in ('*',m) and (not ctx or re.search(ctx,s)):out=out.replace(a,b)
 for model,a,b,name,*_ in aliases:
  if m!=model:continue
  if a.endswith('过流'):
   pattern=a[:2]+r'(?:时|的时候|跑的时候)?(?:跳|报|提示)?过流'
   out=re.sub(pattern,name,out)
  elif a in out:out=out.replace(a,name)
 return out
for t in ['跳闸','通讯不上','没有过流','过流','提速时没有过流','E.OC1','E.PE6','Err16','E160.1']:
 assert rewrite('FR-D800',t)==t
import subprocess,tempfile,numpy as np
C=P/'05_项目代码'
meta=json.loads((I/'bge_m3_v1.json').read_text())
assert meta['key']['sha256']==hashlib.sha256(source.read_bytes()).hexdigest()
assert meta['done']==N
A=np.load(I/'bge_m3_v1.npy',allow_pickle=False)
assert A.shape==(N,1024) and np.allclose(np.linalg.norm(A,axis=1),1,atol=1e-5)
assert all(docs[i][4]==json.loads(line)['text'] for i,line in enumerate(source.open(),1))
from fusion import rrf
assert rrf([3,2],[4,2])[0]==[2,3,4]
models={m:np.array([j for j in sorted(docs) if docs[j][0]==m]) for m in set(x[0] for x in docs.values())}
def search(m,s,v):
 a,sa=retrieve(m,s);ix=models[m]
 scores=A@v
 b=ix[np.argsort(-scores[ix-1],kind='stable')].tolist()
 sb={j:float(scores[j-1]) for j in b}
 c,sc=rrf(a,b)
 return [('BM25',a,sa),('BGE-M3',b,sb),('RRF',c,sc)]
# 加权只使用当前型号的故障名称集合、代码集合，二者不做互查。
import functools
def norm(t):return re.sub(r'\s+','',unicodedata.normalize('NFKC',t)).upper().replace('通讯','通信')
names=collections.defaultdict(set);codes=collections.defaultdict(set)
for m,k,c,n,*_ in csvread(D/'术语词典/第三版/型号词典.csv'):
 if k=='故障':
  names[m].add(norm(n));codes[m].add(norm(c))
def words(t):
 t=re.sub(r'(?i)(?<![A-Z0-9.])E\.[ \t]+(?=1(?:0)?(?![A-Z0-9.]))','E.',t)
 return set(re.findall(r'(?<![A-Z0-9.])[A-Z0-9]+(?:\.[A-Z0-9]+)*(?![A-Z0-9.])',unicodedata.normalize('NFKC',t).upper()))
def protocols(t):
 return {x.replace(' ','').replace('-','') for x in re.findall(r'(?<![A-Z0-9])(?:PROFINET|MODBUS(?:[ -]?RTU|[ -]?TCP)?|ETHERNET(?:/IP)?|ETHERCAT|CANOPEN|CANLINK|USB|RS[ -]?485)(?![A-Z0-9])',t.upper())}
def extract(m,s):
 u=norm(s);a={n for n in names[m] if n in u}
 return words(s)&codes[m],{n for n in a if not any(n!=x and n in x for x in a)},protocols(s)
@functools.lru_cache(None)
def parse(i):
 s=docs[i][4];return words(s),norm(s),protocols(s)
def signals(q,i):
 c,n,p=q;cc,txt,pp=parse(i)
 return [len(c&cc)/max(1,len(c)),sum(x in txt for x in n)/max(1,len(n)),len(p&pp)/max(1,len(p))]
def weighted(ids,sc,features,w):
 score={i:sc[i]*(1+sum(x*y for x,y in zip(features[i],w))) for i in ids}
 return sorted(ids,key=lambda i:(-score[i],i)),score
assert 'E.PE' not in words('E.PE6') and 'E.OC1' in words('显示E.OC1，') and 'E160.1' not in words('E160.12')
assert not protocols('PROFINET通信')&protocols('Modbus-RTU通信')
models[None]=np.arange(1,N+1)
configs={'RRF':(0,0,0),'加权':(.1,.1,.1),'去代码':(0,.1,.1),'去名称':(.1,0,.1),'去协议':(.1,.1,0),'权重0.05':(.05,)*3,'权重0.20':(.2,)*3}
def candidates(m,s,v):
 _,ids,sc=search(m,s,v)[2]
 q=extract(m,s);feats={i:signals(q,i) for i in ids}
 return ids,sc,q,feats
# 仅使用提问文本和片段结构，不读取问题编号、参考页或答案进行加权。
def intent(m,s):
 if re.search('如何处理|怎么办|怎么解决|排查|如何解决|怎么处理|什么原因|原因是什么',s):return '排查'
 if re.search('如何设置|怎么设|怎么调|设定范围|默认值|通信地址|参数号|哪个参数',s):return '参数'
 if words(s)&codes[m]:return '查含义'
 if re.search('代码|故障码|报警码|报什么码|面板.*显示|什么码',s):return '查代码'
 return '未知'
@functools.lru_cache(None)
def structure(i):
 m,_,_,_,s,_=docs[i]
 result=set()
 if re.search('设定范围|默认值|出厂值|通信地址|参数说明|设定值|更改方式',s):result.add('参数')
 if re.search('处理措施|故障原因|检查要点|排除方法|处理对策|故障排除|措施 *[|]',s):result.add('排查')
 for line in s.splitlines():
  if not words(line)&codes[m]:continue
  if re.search('[一-鿿]{2,}',line) and re.search(r'[|：:（(]',line) and not re.search('^参照|^注[：:]|^•',line.strip()):
   result.add('代码表')
   if '操作面板显示' in line or '默认故障级别' in s or '内容 |' in s:result.add('说明')
 return result
def match(t,features):
 if t=='查代码':return int('代码表' in features)
 if t=='查含义':return 1 if '说明' in features else .5 if '代码表' in features else 0
 return int(t in features)
assert intent('V1000','Err16怎么处理')=='排查'
assert intent('MD630','通信超时怎么设置')=='参数'
assert intent('V1000','跳闸了')=='未知'
assert intent('FR-E800','E.OC2含义')=='查含义'
assert intent('FR-D800','输入缺相是什么代码')=='查代码'
variants={'RRF':(0,0,0,0),'仅术语':(.1,.1,.1,0),'仅意图':(0,0,0,.1),'联合':(.1,.1,.1,.1),'联合0.05':(.1,.1,.1,.05),'联合0.20':(.1,.1,.1,.2)}
def rank(m,s,v):
 ids,sc,q,f=candidates(m,s,v);t=intent(m,s)
 feats={i:f[i]+[match(t,structure(i))] for i in ids}
 return t,sc,feats,{tag:weighted(ids,sc,feats,w) for tag,w in variants.items()}
