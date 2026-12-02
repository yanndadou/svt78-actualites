import json
from datetime import datetime, timezone
from pathlib import Path
import feedparser
import requests

url = 'https://lejournal.cnrs.fr/rss/187'
r = requests.get(url, timeout=40, headers={'User-Agent':'SVT78 educational RSS reader/1.0'})
r.raise_for_status()
feed = feedparser.parse(r.content)
articles = [{'source':'CNRS Le Journal','titre':e.title,'lien':e.link,'date':e.get('published','')} for e in feed.entries if e.get('title') and e.get('link','').startswith(('https://','http://'))][:20]
if not articles:
    raise RuntimeError('Aucun article récupéré : ancien fichier conservé.')
Path('actualites.json').write_text(json.dumps({'actualisation':datetime.now(timezone.utc).isoformat(),'articles':articles},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(f'{len(articles)} articles récupérés')
