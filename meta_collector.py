"""Read-only Meta sample collector. Local private output only; never run in public CI."""
import os,json,re,argparse
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.parse import urlencode,urlparse
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
HOSTS={'instagram':'graph.facebook.com','threads':'graph.threads.net'}
POST_HOSTS={'instagram':{'instagram.com','www.instagram.com'},'threads':{'threads.net','www.threads.net','threads.com','www.threads.com'}}
def get(network,path,params,token):
    if not token: raise ValueError('Missing authorization')
    url='https://'+HOSTS[network]+'/'+path+'?'+urlencode(params)
    req=Request(url,headers={'Authorization':'Bearer '+token,'Accept':'application/json'})
    with build_opener(NoRedirect()).open(req,timeout=20) as r: raw=r.read(2_000_001)
    if len(raw)>2_000_000: raise ValueError('Response too large')
    d=json.loads(raw)
    if not isinstance(d,dict) or 'error' in d or not isinstance(d.get('data'),list): raise ValueError('Invalid API response')
    return d['data']
def count(x): return x if type(x) is int and 0<=x<=9007199254740991 else None
def normalize(network,rows):
    out=[];seen=set()
    for r in rows[:25]:
        if not isinstance(r,dict):continue
        u=r.get('permalink')
        if not isinstance(u,str):continue
        try:
            p=urlparse(u)
            if p.scheme!='https' or p.hostname not in POST_HOSTS[network] or p.username or p.password:continue
        except ValueError:continue
        clean='https://'+p.hostname+p.path
        if clean in seen:continue
        seen.add(clean)
        out.append({'url':clean,'likes':count(r.get('like_count')),'comments':count(r.get('comments_count'))})
    return out
def collect(queries,env=os.environ,requester=get,network='both'):
    if len(queries)>10:raise ValueError('At most 10 queries per run')
    d={'version':1,'at':datetime.now(timezone.utc).isoformat(),'sources':{'instagram':[],'threads':[]}}
    for q in dict.fromkeys(queries):
        for k in HOSTS:
            if network not in ('both',k):continue
            b={'query':q,'status':'pending','posts':[]};d['sources'][k].append(b)
            try:
                if k=='instagram':
                    token=env.get('META_IG_TOKEN');uid=env.get('META_IG_USER_ID','');version=env.get('META_GRAPH_VERSION','')
                    if not token or not uid or not version:continue
                    if not re.fullmatch(r'v[0-9]+\.[0-9]+',version) or not re.fullmatch(r'[0-9]+',uid):raise ValueError('Invalid config')
                    tag=q.lstrip('#')
                    if not re.fullmatch(r'\w{1,100}',tag):raise ValueError('Hashtag requires single term')
                    ids=requester(k,version+'/ig_hashtag_search',{'user_id':uid,'q':tag},token)
                    if not ids:b['status']='ok';continue
                    hid=str(ids[0].get('id',''))
                    if not re.fullmatch(r'[0-9]+',hid):raise ValueError('Invalid hashtag id')
                    rows=requester(k,version+'/'+hid+'/recent_media',{'user_id':uid,'fields':'id,permalink,like_count,comments_count','limit':25},token)
                else:
                    token=env.get('META_THREADS_TOKEN')
                    if not token:continue
                    rows=requester(k,'v1.0/keyword_search',{'q':q,'search_type':'RECENT','fields':'id,permalink,timestamp','limit':25},token)
                b.update(status='ok',posts=normalize(k,rows))
            except Exception:b.update(status='error',posts=[])
    return d
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('queries',nargs='+');p.add_argument('--network',choices=['both','instagram','threads'],default='both');a=p.parse_args()
    if any(not q.strip() or len(q)>100 for q in a.queries):p.error('Invalid query')
    d=collect(a.queries,network=a.network)
    dest=Path(__file__).resolve().parent/'meta.private.json'
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False)
    print('Arquivo privado criado. Não publique nem faça commit.')
