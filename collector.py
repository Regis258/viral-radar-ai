"""Public source collector. No paid service, secrets or social scraping."""
import json, os, re, sys, unicodedata
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode, urlparse
import xml.etree.ElementTree as ET
BASE=Path(__file__).resolve().parent
DATA=BASE/'data.json'
GOOGLE='https://trends.google.com/trending/rss?geo=BR'
APPLE='https://rss.applemarketingtools.com/api/v2/br/music/most-played/50/songs.json'
SOURCES={'google':GOOGLE,'apple':APPLE}

def stamp(): return datetime.now(timezone.utc).isoformat()
def empty(): return {'version':2,'updated_at':None,'sources':{k:{'status':'pending','last_attempt':None,'last_success':None,'items':[],'history':[]} for k in SOURCES}}
def read(path=DATA):
    if not path.exists(): return empty()
    obj=json.loads(path.read_text(encoding='utf-8'))
    if obj.get('version')!=2 or not isinstance(obj.get('sources'),dict): raise ValueError('Formato de histórico inválido')
    return obj

def fetch(url):
    with urlopen(Request(url,headers={'User-Agent':'ViralRadarAI/2.0 (public feed reader)','Accept':'application/json, application/rss+xml, application/xml'}),timeout=15) as r:
        raw=r.read(3_000_001)
    if len(raw)>3_000_000: raise ValueError('Resposta excede limite')
    return raw

def parse_google(raw):
    root=ET.fromstring(raw); out=[]; seen=set()
    for item in root.findall('./channel/item'):
        name=(item.findtext('title') or '').strip()
        if not name or name.casefold() in seen: continue
        seen.add(name.casefold())
        traffic=next((x.text for x in item if x.tag.split('}')[-1]=='approx_traffic'),None)
        out.append({'id':name.casefold(),'name':name,'traffic':traffic,'published':item.findtext('pubDate'),'url':'https://trends.google.com/trending?'+urlencode({'geo':'BR','query':name})})
    if not out: raise ValueError('Feed sem assuntos interpretáveis')
    return out[:100]

def parse_apple(raw):
    feed=json.loads(raw)['feed']; out=[]; seen=set()
    if feed.get('country','br').lower()!='br': raise ValueError('Região do ranking incompatível')
    for rank,item in enumerate(feed['results'],1):
        ident=str(item.get('id','')); name=item.get('name'); artist=item.get('artistName'); url=item.get('url','')
        if not ident or ident in seen or not isinstance(name,str) or not isinstance(artist,str) or urlparse(url).scheme!='https' or urlparse(url).hostname!='music.apple.com': continue
        seen.add(ident);out.append({'id':ident,'name':name,'artist':artist,'rank':rank,'url':url})
    if not out: raise ValueError('Ranking sem faixas interpretáveis')
    return out[:50]

def update(path=DATA,fetcher=fetch,now=None):
    d=read(path); now=now or stamp(); current=datetime.fromisoformat(now)
    for key,url in SOURCES.items():
        s=d['sources'].setdefault(key,empty()['sources'][key]); s['last_attempt']=now
        try:
            items=(parse_google if key=='google' else parse_apple)(fetcher(url))
            s.update(status='ok',last_success=now,items=items,error=None)
            snapshot={'at':now,'items':{i['id']:(i['rank'] if key=='apple' else i.get('traffic')) for i in items}}
            hist=[h for h in s.get('history',[]) if current-timedelta(days=7)<=datetime.fromisoformat(h['at'])<current]
            s['history']=(hist+[snapshot])[-337:]
        except Exception as exc:
            s.update(status='error',error=str(exc)[:240])
    d['updated_at']=now
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf-8');os.replace(tmp,path)
    return d

if __name__=='__main__':
    result=update()
    for k,s in result['sources'].items(): print(k,s['status'],len(s['items']),s.get('error') or '')
