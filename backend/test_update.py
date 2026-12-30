import unittest
from unittest.mock import patch
import details,server
class UpdateTests(unittest.TestCase):
    def test_skill_extras(self):
        m={'player_data':{'experience':{'SKILL_FARMING':100,'SKILL_FORAGING':100,'SKILL_MINING':100}},'skill_tree':{'experience':{'mining':1247000,'foraging':547000}},'mining_core':{'powder_mithril':10,'powder_gemstone':20,'powder_glacite':30}}
        with patch.object(details,'repo',return_value={'leveling_xp':[10]*60,'leveling_caps':{'farming':60,'mining':60,'foraging':50}}): r=server.skill_details(m,{'garden_experience':60120})
        self.assertEqual([x['label'] for x in r],['Mining','Foraging','Farming']);self.assertEqual(r[0]['extra'][0]['value'],'10');self.assertEqual(r[1]['extra'][0]['value'],'8');self.assertEqual(r[2]['extra'][0]['value'],'15');self.assertNotIn('XP level',r[1]['value'])
    def test_gold(self):
        with patch.object(details,'repo',side_effect=lambda path:{'nbttag':'Value:"abcd"'} if path=='items/GOLD_BONZO_HEAD.json' else {}): r=server.dungeon_rows({})
        self.assertEqual(next(x for x in r if x.get('short')=='F1')['texture'],'abcd');self.assertFalse(any(x.get('short')=='E' for x in r));self.assertEqual(sum('short' in x for x in r),14)
    def test_head_fallback(self):
        with patch.object(details,'repo',return_value={'itemid':'minecraft:skull','nbttag':'Value:"abcd"'}): r=details.item_row({'id':339,'tag':{'ExtraAttributes':{'id':'TEST'}}},'Accessory bag')
        self.assertEqual(r['texture'],'abcd');self.assertEqual(r['item'],'player_head')
    def test_inventory_slots(self):
        inv=[{'id':276}]+[{}]*35
        with patch.object(details,'unpack',side_effect=lambda b:inv if b else []): r=details.gear({'inventory':{'inv_contents':{'data':'x'}}})
        a=r.index(details.heading('Inventory'));b=r.index(details.heading('Active Armor')); self.assertEqual(len(r[a+1:b]),36);self.assertEqual(r[a+28]['item'],'diamond_sword')
    def test_loadout(self):
        m={'loadout':{'loadouts':{'1':{'armor_set_id':2,'equipment_set_id':3}},'armor':{'2':{'HELMET':{'data':'x'}}},'equipment':{'3':{'EQUIPMENT_SLOT_1':{'data':'y'}}}}}
        with patch.object(details,'unpack',side_effect=lambda b:[{'id':310}] if b else []): r=details.gear(m)
        slot=next(x for x in r if x.get('kind')=='container');self.assertEqual(slot['item'],'diamond_helmet');self.assertEqual(len(slot['contents']),2)
if __name__=='__main__':unittest.main()
