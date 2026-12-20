import collections

def rrf(a,b,k=60,depth=50):
 sc=collections.defaultdict(float)
 for xs in (a,b):
  for rank,j in enumerate(xs[:depth],1):sc[j]+=1/(k+rank)
 return sorted(sc,key=lambda j:(-sc[j],j)),sc
