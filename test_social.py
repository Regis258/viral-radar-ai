import json,tempfile,unittest
from pathlib import Path
from social_collector import run,normalize
HASHTAGS={'code':0,'data':{'filter_info':{'country_code':'BR','date_range':'7DAY','advertiser_id':'PRIVATE-ID'},'list':[{'hashtag_id':'1','hashtag_name':'TESTE','rank_position':2,'posts':40,'views':1000,'raw_private':'PRIVATE'}]}}
MUSIC={'code':0,'data':{'list':[{'commercial_music_id':'9','commercial_music_name':'TESTE','artist':'Artista fictício','rank_position':3,'preview_url':'https://private.invalid'}]}}
ENV={'TIKTOK_ADS_TOKEN':'SECRET','TIKTOK_ADVERTISER_ID':'PRIVATE-ID','TIKTOK_ORGANIC_TOKEN':'SECRET2','TIKTOK_BUSINESS_ID':'PRIVATE-ID2'}
class SocialTests(unittest.TestCase):
    def test_public_opt_in_and_privacy(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'social.json'; calls=[]
            def req(endpoint,params,token):
                calls.append(params)
                return MUSIC if '/cml/' in endpoint else HASHTAGS
            d=run(p,ENV,req,public=True); self.assertFalse(calls);self.assertEqual(d['sources']['hashtags']['status'],'pending')
            d=run(p,{**ENV,'TIKTOK_PUBLIC_DATA_APPROVED':'yes'},req,'2026-12-02T03:00:00+00:00',True)
            self.assertEqual(len(calls),2);self.assertEqual(d['sources']['hashtags']['items'][0]['posts'],40)
            self.assertNotIn('PRIVATE',p.read_text());self.assertNotIn('SECRET',p.read_text());self.assertNotIn('preview_url',p.read_text())
            def fail(*args):raise Exception('SECRET')
            e=run(p,{**ENV,'TIKTOK_PUBLIC_DATA_APPROVED':'yes'},fail,'2026-12-02T04:00:00+00:00',True)
            self.assertEqual(e['sources']['hashtags']['status'],'error');self.assertEqual(e['sources']['hashtags']['items'],d['sources']['hashtags']['items']);self.assertNotIn('SECRET',p.read_text())
            run(p,ENV,req,public=True);self.assertEqual(json.loads(p.read_text())['sources']['hashtags']['items'],[])
    def test_unknown_not_zero(self):
        a=normalize({'code':0,'data':{'list':[{'hashtag_id':'1','hashtag_name':'TESTE'}]}},'hashtags')[0]
        self.assertIsNone(a['rank']);self.assertIsNone(a['views']);self.assertIsNone(a['posts'])
    def test_wrong_region_and_error(self):
        with self.assertRaises(ValueError):normalize({'code':0,'data':{'list':[],'filter_info':{'country_code':'US'}}},'hashtags')
        with self.assertRaises(ValueError):normalize({'code':401,'data':{}},'music')
