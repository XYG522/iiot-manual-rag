"""编码开发问题或一条交互查询。"""
from bge_dense_v1 import *
import csv
if len(sys.argv)>1:
 queries=[sys.argv[1]]
else:
 with (R/'查询文本.csv').open(encoding='utf-8-sig') as f:queries=list(dict.fromkeys(r[3] for r in list(csv.reader(f))[1:]))
v=tok(queries)['input_ids']
assert max(map(len,v))<=8192
a=np.vstack([embed(v[i:i+16]) for i in range(0,len(v),16)])
assert np.isfinite(a).all() and np.allclose(np.linalg.norm(a,axis=1),1,atol=1e-5)
if len(sys.argv)>1:np.save(sys.argv[2],a[0])
else:np.savez(R/'开发问题.npz',text=queries,vectors=a)
print('查询编码',a.shape)
