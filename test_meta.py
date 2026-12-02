import unittest
from meta_collector import collect,normalize
class MetaTests(unittest.TestCase):
    def test_pending_no_requests(self):
        def denied(*args):self.fail('request without authorization')
        d=collect(['moda'],{},denied)
        self.assertEqual(d['sources']['instagram'][0]['status'],'pending')
        self.assertEqual(d['sources']['threads'][0]['status'],'pending')
    def test_authorized_sample(self):
        def fake(network,path,params,token):
            if path.endswith('ig_hashtag_search'):return [{'id':'1'}]
            if network=='instagram':return [{'permalink':'https://www.instagram.com/p/test/?private=1','like_count':3},{'permalink':'https://bad.example/test'}]
            return [{'permalink':'https://www.threads.net/@example/post/test','username':'not retained'}]
        env={'META_IG_TOKEN':'TEST','META_IG_USER_ID':'1','META_GRAPH_VERSION':'v27.0','META_THREADS_TOKEN':'TEST'}
        d=collect(['moda'],env,fake)
        self.assertEqual(d['sources']['instagram'][0]['posts'],[{'url':'https://www.instagram.com/p/test/','likes':3,'comments':None}])
        self.assertEqual(d['sources']['threads'][0]['posts'][0]['likes'],None)
        self.assertNotIn('TEST',str(d))
    def test_invalid_link(self):
        self.assertEqual(normalize('instagram',[{'permalink':'javascript:alert(1)'},{'permalink':'https://user:pass@instagram.com/p/x'}]),[])
