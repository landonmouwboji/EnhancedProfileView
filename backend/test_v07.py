import unittest
from unittest.mock import patch
import details,server
class V07(unittest.TestCase):
    def test_social(self):
        with patch.object(details,'repo',return_value={}):
            self.assertEqual(details.skills({'SKILL_SOCIAL2':272800},{})[0]['computed_level'],25)
            self.assertEqual(details.skills({'SKILL_SOCIAL':549},{})[0]['computed_level'],3)
    def test_whispers_nested(self):
        m={'skill_tree':{'currencies':{'forest_whispers':{'balance':123},'whispers_desert':0}}}
        self.assertEqual(server.whisper_balance(m,'forest'),123)
        self.assertEqual(server.whisper_balance(m,'desert'),0)
        self.assertIsNone(server.whisper_balance({'spent':{'forest_whispers':123}},'forest'))
    def test_official_texture(self):
        with patch.object(details,'repo',return_value={}),patch.object(details,'official_items',return_value={'TEST_HEAD':{'skin':{'value':'a'*64}}}):
            r=details.item_row({'id':339,'tag':{'ExtraAttributes':{'id':'TEST_HEAD'}}},'Equipment')
        self.assertEqual(r['item'],'player_head');self.assertTrue(r['texture'])
    def test_averages(self):
        rows=[{'label':k,'computed_level':40} for k in ['Mining','Foraging','Farming','Combat','Enchanting','Taming','Fishing','Alchemy','Carpentry','Hunting']]
        self.assertEqual(server.skill_average(rows),'40.00');self.assertIsNone(server.skill_average(rows[:-1]))
        m={'dungeons':{'player_classes':{k:{'experience':50} for k in ('archer','berserk','tank','healer','mage')}}}
        with patch.object(details,'repo',return_value={'catacombs':[50,75]}):
            self.assertIn({'label':'Class Average','value':'1.00'},server.dungeon_rows(m))
    def test_overview_xp(self):
        with patch.object(details,'repo',return_value={}):r=server.transform({'members':{'u':{'leveling':{'experience':51542}}}},'u')
        self.assertEqual(r['sb_xp'],51542);self.assertIn('Bank',[x['label'] for x in r['overview']])
