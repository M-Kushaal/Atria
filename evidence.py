"""Source inspection search. Draft passages cannot support clinical candidates."""
from pathlib import Path
import json, unicodedata, re, math
from collections import Counter
ROOT=Path(__file__).parent
SOURCE=ROOT/'Old/corpus/staging/sarit-panchakarma-2026-11-14/draft-bundle.json'
def records():
    if not SOURCE.exists(): return []
    return json.loads(SOURCE.read_text(encoding='utf-8'))['passages']
def tokens(text):
    text=''.join(c for c in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(c))
    return re.findall(r'\w+',text)
def search(query='',work=''):
    rows=[p for p in records() if not work or p['work']==work]
    q=tokens(query)
    ranked=[]
    frequencies=Counter()
    if q:
        for p in rows:
            frequencies.update(set(tokens(p.get('sanskrit',''))).intersection(q))
    for p in rows:
        words=Counter(tokens(' '.join(str(p.get(k,'')) for k in ['work','locator','sanskrit','adhyaya','sthana']))) if q else {}
        score=sum((words.get(t,0)/(words.get(t,0)+1.2))*math.log(1+len(rows)/(1+frequencies[t])) for t in q) if q else 0
        if not q or score>0: ranked.append((score,p))
    ranked.sort(key=lambda x:-x[0])
    return {'total':len(ranked),'indexed':len(records()),'method':'Normalized lexical ranking; semantic retrieval not connected','results':[p for _,p in ranked[:30]],'clinical_eligible':0}
