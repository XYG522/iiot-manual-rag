from config import DATA_ROOT
from pathlib import Path
import json,base64,csv,hashlib,pymupdf
import os
os.chdir(Path(__file__).resolve().parent)
v=Path(os.environ.get('IIOT_ASSETS',DATA_ROOT/'系统初稿_v1')).expanduser()
p=DATA_ROOT/'03_设备手册'
src=p/'手册来源清单.csv'
records={x['文件名']:x for x in csv.DictReader(src.open(encoding='utf-8-sig'))}
obj=json.loads((v/'资料.js').read_text()[len('const db='):-1])
def img(data):return 'data:image/png;base64,'+base64.b64encode(data).decode()
obj['images']={k:img((v/name).read_bytes()) for k,name in obj['images'].items()}
for b in obj['books']:
 f=p/b['name'];r=records[f.name]
 assert hashlib.sha256(f.read_bytes()).hexdigest()==r['SHA256']
 b['official']=r['厂家链接']
 with pymupdf.open(f) as d:
  b['cover']=img(d[0].get_pixmap(matrix=pymupdf.Matrix(.68,.68)).tobytes())
Path('docs.json').write_text(json.dumps(obj['docs'],ensure_ascii=False))
for i,b in enumerate(obj['books']):b['url']='/manual/'+str(i)
s=Path('layout.html').read_text().replace('/*CSS*/',Path('style.css').read_text()).replace('/*DB*/',json.dumps(obj,separators=(',',':'),ensure_ascii=False).replace('<',r'\u003c')).replace('/*APP*/',Path('app.js').read_text())
Path('手册工作台.html').write_text(s)
