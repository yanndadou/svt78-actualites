import json, calendar, re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from html import unescape
import feedparser
import requests

SOURCES = [
 ('CNRS Le Journal','Vivant','https://lejournal.cnrs.fr/rss/4'),
 ('CNRS Le Journal','Biodiversité','https://lejournal.cnrs.fr/rss/187'),
 ('Inserm','Santé','https://www.inserm.fr/actualite/feed'),
 ('CNRS Terre et Univers','Géosciences','https://www.insu.cnrs.fr/fr/rss/news.rss'),
]
P=Path('actualites.json')
now=datetime.now(timezone.utc)
headers={'User-Agent':'SVT78 educational RSS reader/2.0'}
def plain(s):
 return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', s or '')).split())
def date(e):
 t=e.get('published_parsed') or e.get('updated_parsed')
 return datetime.fromtimestamp(calendar.timegm(t),timezone.utc) if t else None
def image(e):
 for m in e.get('media_thumbnail',[])+e.get('media_content',[])+e.get('links',[]):
  u=m.get('url') or m.get('href','')
  if m.get('medium')=='audio' or m.get('medium')=='video': continue
  if m in e.get('links',[]) and not m.get('type','').startswith('image/'): continue
  if m.get('type') and not m['type'].startswith('image/'): continue
  u=urljoin(e.get('link',''),u)
  if u.startswith('https://'): return u
 return ''
items={}
try:
 for a in json.loads(P.read_text(encoding='utf-8')).get('articles',[]):
  from email.utils import parsedate_to_datetime
  try: t=datetime.fromisoformat(a['date'])
  except ValueError: t=parsedate_to_datetime(a['date'])
  if t.tzinfo is None: t=t.replace(tzinfo=timezone.utc)
  a['date']=t.isoformat(); items[a['lien']]=a
except (OSError,ValueError,TypeError,KeyError): pass
success=0
for source,theme,url in SOURCES:
 try:
  r=requests.get(url,timeout=35,headers=headers); r.raise_for_status()
  f=feedparser.parse(r.content)
  if not f.entries: raise ValueError('Flux vide ou invalide')
  success+=1
  count=0
  for e in f.entries:
   t=date(e); link=e.get('link',''); title=plain(e.get('title',''))
   if not t or not title or not link.startswith('https://'): continue
   link=link.split('#')[0]
   summary=plain(e.get('summary',''))
   if len(summary)>180: summary=summary[:177].rsplit(' ',1)[0]+'…'
   items[link]={'source':source,'theme':theme,'titre':title,'lien':link,'date':t.isoformat(),'resume':summary,'image':image(e)}
   count+=1
  print(source,theme,count,'articles')
 except Exception as exc: print(f'AVERTISSEMENT {source}: {exc}')
if not success: raise RuntimeError('Tous les flux ont échoué; ancien fichier conservé.')
valid=[]
for a in items.values():
 try:
  t=datetime.fromisoformat(a['date'])
  if now-timedelta(days=60)<=t<=now+timedelta(days=1): valid.append(a)
 except (ValueError,TypeError): pass
valid.sort(key=lambda a:datetime.fromisoformat(a['date']),reverse=True)
selected=[]; counts={}; titles=set()
for a in valid:
 k=a['source']; title=a['titre'].casefold()
 if counts.get(k,0)>=12 or title in titles: continue
 selected.append(a); titles.add(title); counts[k]=counts.get(k,0)+1
 if len(selected)==30: break
if not selected: raise RuntimeError('Aucune actualité récente; ancien fichier conservé.')
P.write_text(json.dumps({'actualisation':now.isoformat(),'articles':selected},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(len(selected),'actualités retenues')
