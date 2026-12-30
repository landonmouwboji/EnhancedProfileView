import io,json,unittest
from unittest.mock import patch
import server,details,networth
class V06(unittest.TestCase):
    def test_whispers(self):
        m={'player_data':{'experience':{'SKILL_FORAGING':100}},'foraging_core':{'forests_whispers':400,'desert_whispers':0}}
        with patch.object(details,'repo',return_value={}): r=server.skill_details(m)[0]
        self.assertEqual([x['label'] for x in r['extra']], ['Heart of the Forest'])
    def test_api(self):
        with patch.dict('os.environ',{'EPV_SKYHELPER_URL':'http://localhost:3000','EPV_SKYHELPER_TOKEN':'test'}),patch.object(networth.urllib.request,'urlopen',return_value=io.BytesIO(b'{"status":200,"data":{"networth":1234567}}')) as call:
            self.assertEqual(networth.calculate({'inventory':{}},20,{}),'1,234,567')
            req=call.call_args.args[0]; self.assertEqual(req.full_url,'http://localhost:3000/v2/networth');self.assertEqual(json.loads(req.data)['bankBalance'],20);self.assertEqual(req.get_header('Authorization'),'test')
    def test_failure(self):
        with patch.dict('os.environ',{'EPV_SKYHELPER_URL':'http://localhost:3000'}),patch.object(networth.urllib.request,'urlopen',side_effect=OSError):self.assertIsNone(networth.calculate({'inventory':{}},0))
    def test_partial(self):
        with patch.dict('os.environ',{'EPV_SKYHELPER_URL':'http://localhost:3000'}),patch.object(networth.urllib.request,'urlopen',return_value=io.BytesIO(b'{"data":{"networth":0,"noInventory":true}}')):self.assertEqual(networth.calculate({'inventory':{}},None),'0 (partial)')
    def test_overview(self):
        with patch.object(details,'repo',return_value={}):r=server.transform({'members':{'u':{'leveling':{'experience':51500}}}},'u',worth='42')
        self.assertEqual(r['overview'][0]['value'],'515');self.assertEqual(r['overview'][1],{'label':'Networth','value':'42'})
