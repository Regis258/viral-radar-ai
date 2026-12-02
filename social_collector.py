"""Opt-in, read-only TikTok Discovery integration. Private by default.
Never commit raw API responses, account identifiers, credentials or private results.
"""
import json, os, re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote

BASE=Path(__file__).resolve().parent
API='https://business-api.tiktok.com/open_api/v1.3'
KINDS=('hashtags','music')
LINKS={'hashtags':'https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en?countryCode=BR',
       'music':'https://ads.tiktok.com/business/creativecenter/inspiration/popular/music/pc/en?countryCode=BR'}
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def request(endpoint,params,token):
    req=Request(API+endpoint+'?'+urlencode(params),headers={'Access-Token':token,'Accept':'application/json'})
    try:
        with build_opener(NoRedirect()).open(req,timeout=20) as res:
            raw=res.read(3_000_001)
        if len(raw)>3_000_000: raise ValueError('Resposta acima do limite')
        return json.loads(raw)
    except HTTPError as e: raise ValueError('TikTok HTTP '+str(e.code)) from None
    except (URLError,TimeoutError): raise ValueError('Falha de rede TikTok') from None

def number(value,minimum=0):
    if isinstance(value,str) and re.fullmatch(r'[0-9]+',value): value=int(value)
    return value if type(value) is int and minimum<=value<=9007199254740991 else None

def label(value):
    return value.strip()[:200] if isinstance(value,str) else ''

def normalize(payload,kind):
    if not isinstance(payload,dict) or type(payload.get('code')) is not int or payload['code']!=0:
        raise ValueError('TikTok API recusou a consulta ou retornou formato desconhecido')
    data=payload.get('data')
    if not isinstance(data,dict) or not isinstance(data.get('list'),list): raise ValueError('Lista ausente na resposta TikTok')
    filter_info=data.get('filter_info')
    if isinstance(filter_info,dict):
        if filter_info.get('country_code','BR')!='BR' or filter_info.get('date_range','7DAY')!='7DAY':
            raise ValueError('Região ou janela divergente')
    items=[]; seen=set()
    for row in data['list'][:200]:
        if not isinstance(row,dict): continue
        ident=label(row.get('hashtag_id' if kind=='hashtags' else 'commercial_music_id'))
        name=label(row.get('hashtag_name' if kind=='hashtags' else 'commercial_music_name'))
        if not ident or not name or ident in seen or not re.fullmatch(r'[0-9]+',ident): continue
        seen.add(ident)
        item={'id':ident,'name':name,'rank':number(row.get('rank_position'),1)}
        if kind=='hashtags':
            item.update(posts=number(row.get('posts')),views=number(row.get('views')),
                        rank_change=row.get('rank_change') if type(row.get('rank_change')) is int else None)
        else: item['artist']=label(row.get('artist'))
        items.append(item)
    if data['list'] and not items: raise ValueError('Nenhum item reconhecido; esquema precisa de revisão')
    return sorted(items,key=lambda x:(x['rank'] is None,x['rank'] or 0,x['name']))

def collect(kind,env,requester=request):
    if kind=='hashtags':
        token=env.get('TIKTOK_ADS_TOKEN',''); ident=env.get('TIKTOK_ADVERTISER_ID','')
        endpoint='/discovery/trending_list/'
        params={'advertiser_id':ident,'discovery_type':'HASHTAG','country_code':'BR','date_range':'7DAY'}
    elif kind=='music':
        token=env.get('TIKTOK_ORGANIC_TOKEN',''); ident=env.get('TIKTOK_BUSINESS_ID','')
        endpoint='/discovery/cml/trending_list/'
        params={'business_id':ident,'country_code':'BR','date_range':'7DAY'}
    else: raise ValueError('Fonte desconhecida')
    if not token or not ident: return None
    return normalize(requester(endpoint,params,token),kind)

def empty():
    return {'version':1,'region':'BR','window':'7DAY','updated_at':None,'sources':{k:{'status':'pending','last_success':None,'items':[],'history':[]} for k in KINDS}}

def run(path,env=os.environ,requester=request,now=None,public=False):
    if public and env.get('TIKTOK_PUBLIC_DATA_APPROVED')!='yes':
        # Fail closed: never copy prior authorized results to a public deployment without approval.
        result=empty()
    else:
        result=json.loads(path.read_text(encoding='utf-8')) if path.exists() else empty()
        if result.get('version')!=1 or result.get('region')!='BR' or result.get('window')!='7DAY': raise ValueError('Formato social incompatível')
        now=now or datetime.now(timezone.utc).isoformat(); current=datetime.fromisoformat(now)
        result['updated_at']=now
        for k in KINDS:
            s=result['sources'][k]
            try:
                items=collect(k,env,requester)
                if items is None:
                    s.update(status='pending',error=None)
                    continue
                s.update(status='ok',last_success=now,items=items,error=None)
                history=[h for h in s.get('history',[]) if current-timedelta(days=7)<=datetime.fromisoformat(h['at'])<current]
                s['history']=(history+[{'at':now,'ranks':{i['id']:i['rank'] for i in items if i['rank'] is not None}}])[-337:]
            except Exception:
                # Never emit raw responses, request URLs, identifiers or exception messages.
                s.update(status='error',error='Consulta recusada ou indisponível. Verifique autorização e disponibilidade da API.')
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf-8');os.replace(tmp,path)
    return result

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--public',action='store_true');args=p.parse_args()
    path=BASE/('social.json' if args.public else 'social.private.json')
    d=run(path,public=args.public)
    for k,s in d['sources'].items(): print(k,s['status'],len(s['items']))
