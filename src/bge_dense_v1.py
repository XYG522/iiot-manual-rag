from config import DATA_ROOT
import os,time,json,hashlib,sys
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
import torch,numpy as np
from transformers import AutoModel,AutoTokenizer
P=DATA_ROOT;D=P/'04_数据集';C=P/'05_项目代码';R=P/'06_实验结果/双路开发_v1'
M=C/'models/bge-m3';I=D/'检索索引'
src=D/'清洗语料/passages_v3.jsonl'
texts=[json.loads(x)['text'] for x in src.open()]
torch.set_num_threads(6)
tok=AutoTokenizer.from_pretrained(M,local_files_only=True)
model=AutoModel.from_pretrained(M,local_files_only=True,weights_only=True).eval()
@torch.inference_mode()
def embed(batch):
 x=tok.pad({'input_ids':batch},padding=True,return_tensors='pt')
 return torch.nn.functional.normalize(model(**x).last_hidden_state[:,0,:].float(),dim=-1).numpy()
if __name__=='__main__':
 tokens=tok(texts,padding=False,truncation=False)['input_ids']
 order=sorted(range(len(tokens)),key=lambda i:len(tokens[i]))
 print(len(order),np.percentile(list(map(len,tokens)),[0,50,90,99,100]),sum(map(len,tokens)),flush=True)
 torch.set_num_threads(8)
 t=time.monotonic()
 path=I/'bge_m3_v1.npy';tmp=I/'bge_m3_v1.partial.npy'
 manifest=I/'bge_m3_v1.json'
 key=dict(sha256=hashlib.sha256(src.read_bytes()).hexdigest(),model=json.load((M/'sha256.json').open())['pytorch_model.bin'],count=len(order),dim=1024)
 if tmp.exists():
  stat=json.load(manifest.open());assert key==stat['key']
  arr=np.lib.format.open_memmap(tmp,mode='r+');i=stat['done'];offset=stat['seconds']
 else:
  if path.exists():
   assert json.loads(manifest.read_text())['key']==key
   saved=np.load(path)
   assert saved.shape==(len(order),1024) and np.allclose(np.linalg.norm(saved,axis=1),1,atol=1e-5)
   print('索引已存在，语料一致，向量已核对');quit()
  arr=np.lib.format.open_memmap(tmp,mode='w+',dtype='float32',shape=(len(order),1024));i=offset=0
 def checkpoint():
  arr.flush();s=time.monotonic()-t+offset
  temp=manifest.with_suffix('.tmp')
  temp.write_text(json.dumps(dict(key=key,done=i,seconds=s,device='cpu',threads=8,max_tokens=max(map(len,tokens)),truncated=0),indent=2))
  temp.replace(manifest)
 checkpoint()
 while i<len(order):
  n=max(1,min(32,3000//len(tokens[order[i]])))
  ix=order[i:i+n]
  a=embed([tokens[j] for j in ix])
  assert np.isfinite(a).all() and np.allclose(np.linalg.norm(a,axis=1),1,atol=1e-5)
  arr[ix]=a;i+=len(ix);checkpoint()
  if i%250<n or i==len(order):print(i,round(time.monotonic()-t,2),flush=True)
 assert np.allclose(np.linalg.norm(arr,axis=1),1,atol=1e-5)
 tmp.replace(path)
