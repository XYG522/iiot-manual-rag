import csv,re
from pathlib import Path
with Path(__file__).with_name('扩展词表.csv').open(encoding='utf-8-sig') as f:
    entries=sorted(list(csv.reader(f))[1:],key=lambda r:-len(r[1]))
def expand(m,s,legacy):
    if re.search('没有|并非|没报|不是|未发生|未出现|不曾|未报|还是|或是|或者|并未|排除',s):
        return s,[],''
    spans=[]
    for model,phrase,name,kind,file,start,end,_ in entries:
        if m!=model:continue
        pat=re.escape(phrase)
        if phrase[0].isascii():pat=r'(?<![A-Za-z0-9])'+pat
        for hit in re.finditer(pat,s,re.I):
            l,r=hit.span()
            if any(l<y and r>x for x,y,*_ in spans):continue
            if s[l:l+len(name)]==name or name in s[max(0,l-len(name)):r+len(name)]:continue
            if any(name.endswith(w) and s.startswith(w,r) for w in ('故障','切断','跳闸','报警','时间')):continue
            spans.append((l,r,hit[0],name,file,start,end,kind))
    if len({v[3] for v in spans})>1:
        return s,[],'问题里有多个术语，请指定本次要查的一个参数或报警。'
    if not spans:return legacy(m,s),[],''
    out=s
    log=[]
    for l,r,phrase,name,file,start,end,kind in sorted(spans,reverse=True):
        out=out[:l]+name+out[r:]
        log.append((phrase,name,file,start,end,kind))
    return out,log,''
