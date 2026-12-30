import unittest
from unittest.mock import patch
import details,server
class FinishingTests(unittest.TestCase):
    def test_slayer_tiers(self):
        with patch.object(details,'repo',return_value={'slayer_xp':{'zombie':[5,15]}}):
            r=server.slayer_rows({'zombie':{'xp':15,'boss_kills_tier_0':2,'boss_kills_tier_4':9}})[0]
        self.assertEqual(r['level'],2); self.assertIn('Tier 1: 2',r['tooltip']); self.assertIn('Tier 5: 9',r['tooltip'])
    def test_wardrobe_model(self):
        r=details.wardrobe_container('Set',[{'label':'Helmet','item':'paper','base_item':'paper','item_model':'hypixel:helmet','tooltip':['MYTHIC HELMET']}]);self.assertEqual(r['item_model'],'hypixel:helmet');self.assertEqual(len(r['contents']),1)
    def test_skill_icon(self):
        with patch.object(details,'repo',return_value={'leveling_xp':[5,10],'leveling_caps':{'mining':60}}):
            r=details.skills({'SKILL_MINING':15},{})[0]
        self.assertEqual(r['item'],'diamond_pickaxe');self.assertIn('Level 2 | 15 XP',r['tooltip'])
