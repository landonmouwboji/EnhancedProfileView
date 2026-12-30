import unittest
from unittest.mock import patch
import details,server
class ProgressionTests(unittest.TestCase):
    def test_coop_minions(self):
        p={'members':{'a':{'player_data':{'crafted_generators':['A','B','C']}},'b':{'player_data':{'crafted_generators':['B','D','E']}}},'community_upgrades':{'upgrade_states':[{'upgrade':'minion_slots','tier':3}]}}
        r=server.progression(p,{},items={f'X{i}_GENERATOR_1':{} for i in range(700)})
        self.assertEqual([x['label'] for x in r['progression']],['Faction','Mage Rep','Barbarian Rep'])
    def test_fishing_zero(self):
        self.assertEqual(server.fishing_stats({'player_stats':{'sea_creature_kills':0},'trophy_fish':{'total_caught':15}})[0]['value'],'0')
    def test_collection(self):
        r=server.progression({}, {'nether_island_player_data':{'selected_faction':'Mage','mages_reputation':12,'barbarians_reputation':3}}, {'A':100,'B':50})
        self.assertEqual(r['progression'][0]['value'],'Mage');self.assertEqual(r['progression'][1]['value'],'12');self.assertEqual(r['progression'][2]['value'],'3')
    def test_summary_skips_inventory(self):
        with patch.object(details,'repo',return_value={}),patch.object(details,'gear',side_effect=AssertionError),patch.object(details,'pets',side_effect=AssertionError),patch.object(details,'accessories',side_effect=AssertionError):
            r=server.transform({'members':{'a':{}}},'a',summary=True)
        self.assertEqual(r['gear'],[]);self.assertEqual(r['pets'],[])
    def test_saved_sets_and_backpack(self):
        m={'loadout':{'armor':{'1':{'HELMET':{'data':'helmet'}}},'equipment':{'2':{'EQUIPMENT_SLOT_1':{'data':'equipment'}}}},'inventory':{'backpack_contents':{'0':{'data':'contents'}},'backpack_icons':{'0':{'data':'icon'}}}}
        def unpack(blob):return [{'id':'minecraft:paper','components':{'minecraft:item_model':'hypixel:greater_backpack'}}] if blob and blob.get('data')=='icon' else [{'id':310}] if blob else []
        with patch.object(details,'unpack',side_effect=unpack),patch.object(details,'official_items',return_value={}):r=details.gear(m)
        self.assertEqual(next(x for x in r if x.get('label')=='Backpack 1')['item_model'],'hypixel:greater_backpack')
        self.assertEqual(len(next(x for x in r if x.get('label')=='Saved Armor')['contents']),1)
        self.assertEqual(len(next(x for x in r if x.get('label')=='Saved Equipment')['contents']),1)
