import unittest,struct,gzip,base64
from unittest.mock import patch
import details,server
class Tests(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(details.level(175,[50,125,200]),2)
        self.assertEqual(details.level(0,[100],100,1),1)
        self.assertIsNone(details.level(None,[100]))
    def test_gear(self):
        def text(s): b=s.encode();return struct.pack('>H',len(b))+b
        def tag(t,n,v):return bytes([t])+text(n)+v
        item=tag(2,'id',struct.pack('>h',310))+tag(10,'tag',tag(10,'display',tag(8,'Name',text('§6Test Armor'))+tag(9,'Lore',b'\x08'+struct.pack('>i',1)+text('§6LEGENDARY'))+b'\0')+tag(10,'ExtraAttributes',tag(3,'upgrade_level',struct.pack('>i',8))+tag(3,'rarity_upgrades',struct.pack('>i',1))+b'\0')+b'\0')+b'\0'
        nbt=b'\x0a\0\0'+tag(9,'i',b'\x0a'+struct.pack('>i',1)+item)+b'\0'
        r=details.gear({'inventory':{'inv_armor':{'data':base64.b64encode(gzip.compress(nbt)).decode()}}})[2]
        self.assertEqual(r['item'],'diamond_helmet');self.assertEqual(r['rarity'],'LEGENDARY');self.assertNotIn('Upgrade Level: 8',r['tooltip'])
    def test_transform(self):
        tables={'leveling_xp':[50,125],'leveling_caps':{'combat':60},'catacombs':[50,75],'slayer_xp':{'zombie':[5,15]}}
        with patch.object(details,'repo',return_value=tables):
            r=server.transform({'members':{'u':{'player_data':{'experience':{'SKILL_COMBAT':175}},'slayer':{'slayer_bosses':{'zombie':{'xp':15}}}}}},'u')
        self.assertEqual(r['skills'][0]['value'],'Level 2 | 175 XP');self.assertEqual(r['slayer'][0]['value'],'Level 2 | 15 XP')
    def test_sort_and_storage(self):
        with patch.object(details,'pet',side_effect=lambda x:x):
            r=details.pets([{'rarity':'RARE','level':100},{'rarity':'LEGENDARY','level':20},{'rarity':'LEGENDARY','level':80}])
        self.assertEqual([x['level'] for x in r],[80,20,100])
        with patch.object(details,'unpack',side_effect=lambda blob: [{'id':397,'tag':{'display':{'Name':'Test','Lore':['§6LEGENDARY']}}}] if blob else []):
            m={'inventory':{'ender_chest_contents':{'data':'x'},'backpack_contents':{'0':{'data':'x'}},'bag_contents':{'talisman_bag':{'data':'x'}}}}
            gear=details.gear(m); self.assertEqual([x['label'] for x in gear if x.get('kind')=='container' and not x.get('set_browser')],['Ender Chest','Backpack 1'])
            self.assertEqual(details.accessories(m)[0]['item'],'player_head')
    def test_floor(self):
        with patch.object(details,'repo',return_value={}):
            rows=server.dungeon_rows({'dungeons':{'dungeon_types':{'master_catacombs':{'tier_completions':{'7':12},'fastest_time':{'7':123456}}}}})
        m7=next(r for r in rows if r.get('short')=='M7');self.assertIn('Completions: 12',m7['tooltip']);self.assertIn('Personal best: 2:03.456',m7['tooltip'])
    def test_foraging(self):
        with patch.object(details,'repo',return_value={'leveling_xp':[1]*60,'leveling_caps':{'foraging':50}}):
            rows=details.skills({'SKILL_FORAGING':100000000,'SKILL_FORAGING_LEVEL_CAP':57}, {})
        self.assertEqual(len(rows),1);self.assertIn('57',rows[0]['value'])
if __name__=='__main__':unittest.main()
