"""只修复词典里能唯一识别的编号。"""
import re, unicodedata

def compact(s):return re.sub('[^a-zA-Z0-9]','',s).upper()
def normalize(text,model,models,aliases):
 s=unicodedata.normalize('NFKC',text).strip()
 # 只修复可由词表唯一验证的完整编号，保留其他词和否定语义。
 pat=r'(?<![A-Za-z0-9])(?:[a-zA-Z][a-zA-Z0-9.,。!?_\s·—–－-]*[a-zA-Z0-9])(?![a-zA-Z0-9])'
 s=re.sub(r'(?i)^(FR-[DE]800|V1000|MD630)[\s,，:]+',r'\1，',s)
 explicit=[m for m in models if m and m.upper() in s.upper()]
 scope=model or (explicit[0] if len(explicit)==1 else None)
 def sub(mt):
  raw=mt[0]
  if re.search(r'\d\s*[-、]\s*\d',raw):return raw
  codes={c for m,c in aliases.get(compact(raw),()) if not scope or scope==m}
  if len(codes)!=1 or raw.upper() in codes:return raw
  return next(iter(codes))
 return re.sub(pat,sub,s)
