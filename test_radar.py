import unittest, tempfile, json
from pathlib import Path
from collector import update, empty, parse_google, parse_apple, GOOGLE, APPLE
RSS=b'<rss xmlns:ht="https://trends.google.com/trending/rss"><channel><item><title>TESTE praia</title><ht:approx_traffic>1000+</ht:approx_traffic></item></channel></rss>'
def apple(order=('1','2')):
    return json.dumps({'feed':{'country':'br','results':[{'id':x,'name':'TESTE Faixa '+x,'artistName':'Artista ficticio','url':'https://music.apple.com/br/song/teste/'+x} for x in order]}}).encode()
class CollectorTests(unittest.TestCase):
    def test_history_and_failure(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'data.json'
            a=update(p,lambda u:RSS if u==GOOGLE else apple(), '2026-11-30T12:00:00+00:00')
            self.assertEqual(a['sources']['google']['items'][0]['traffic'],'1000+')
            b=update(p,lambda u:RSS if u==GOOGLE else apple(('2','1')), '2026-12-01T12:00:00+00:00')
            self.assertEqual(b['sources']['apple']['history'][0]['items']['2'],2)
            self.assertEqual(b['sources']['apple']['items'][0]['rank'],1)
            def fail(u): raise OSError('simulated network failure')
            c=update(p,fail,'2026-12-01T13:00:00+00:00')
            self.assertEqual(c['sources']['apple']['status'],'error')
            self.assertEqual(c['sources']['apple']['items'],b['sources']['apple']['items'])
            self.assertEqual(c['sources']['apple']['last_success'],b['sources']['apple']['last_success'])
    def test_empty(self):
        with self.assertRaises(ValueError): parse_google(b'<rss><channel/></rss>')
        with self.assertRaises(ValueError): parse_apple(b'{"feed":{"results":[]}}')
if __name__=='__main__':unittest.main()
