import unittest
from unittest.mock import patch
import details,server
class PatchTests(unittest.TestCase):
    def test_dungeoneering_filtered(self):
        with patch.object(details,'repo',return_value={'leveling_caps':{'mining':60,'dungeoneering':50},'leveling_xp':[50]}):
            self.assertEqual([r['label'] for r in details.skills({'SKILL_MINING':0,'SKILL_DUNGEONEERING':100},{})],['Mining'])
    def test_empty_active_slots(self):
        r=details.gear({})
        for label in ('Active Armor','Active Equipment'):
            i=r.index(details.heading(label));self.assertEqual(r[i+1:i+5],[{'kind':'empty'}]*4)
    def test_middle_slot_preserved(self):
        with patch.object(details,'unpack',return_value=[{}, {'id':310}, {}, {}]),patch.object(details,'official_items',return_value={}):
            r=details.gear({'inventory':{'inv_armor':{'data':'x'}}})
        i=r.index(details.heading('Active Armor'));self.assertEqual(r[i+1]['kind'],'empty');self.assertEqual(r[i+2]['item'],'diamond_helmet')
    def test_unplayed_floor(self):
        with patch.object(details,'repo',return_value={}):
            rows=server.dungeon_rows({'dungeons':{'dungeon_types':{'catacombs':{}}}})
            m7=next(r for r in rows if r.get('short')=='M7');self.assertIn('Completions: 0',m7['tooltip']);self.assertIn('Personal best: No record',m7['tooltip'])
            missing=next(r for r in server.dungeon_rows({}) if r.get('short')=='M7');self.assertIn('Completions: Unavailable',missing['tooltip'])
    def test_zero_powder(self):
        with patch.object(details,'repo',return_value={'leveling_caps':{'mining':60},'leveling_xp':[50]}):
            r=server.skill_details({'player_data':{'experience':{'SKILL_MINING':0}},'mining_core':{}})[0]
        self.assertEqual(next(x for x in r['extra'] if x['label']=='Glacite powder')['value'],'0')
