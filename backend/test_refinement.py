import unittest
from unittest.mock import patch
import details,server
class Refinement(unittest.TestCase):
    def test_legacy_dye(self):
        r=details.item_row({'id':299,'tag':{'display':{'color':0x123456}}},'Armor'); self.assertEqual(r['dye_color'],0x123456)
    def test_modern_dye(self):
        r=details.item_row({'id':'minecraft:leather_boots','components':{'minecraft:dyed_color':{'rgb':0xff00ff}}},'Armor');self.assertEqual(r['dye_color'],0xff00ff)
    def test_variant_head(self):
        with patch.object(details,'repo',return_value={'nbttag':'Value:"abcd",Signature:"efgh"'}) as repo:
            r=details.item_row({'id':339,'tag':{'ExtraAttributes':{'id':'TEST;1'}}},'Accessory bag')
        repo.assert_called_with('items/TEST%3B1.json');self.assertEqual(r['item'],'player_head');self.assertEqual(r['signature'],'efgh')
    def test_original_texture(self):
        r=details.item_row({'id':339,'tag':{'SkullOwner':{'Properties':{'textures':[{'Value':'abcd'}]}}}},'Gear'); self.assertEqual(r['item'],'player_head')
    def test_storage_padding(self):
        r=details.container('Ender Chest','ender_chest',[{'item':'stone'}]);self.assertEqual(len(r['contents']),45)
        r=details.container('Backpack','chest',[{'item':'stone'}]*10);self.assertEqual(len(r['contents']),18)
    def test_rank(self):
        with patch.object(server,'get',side_effect=[{'player':{'monthlyPackageRank':'SUPERSTAR','rankPlusColor':'DARK_PURPLE','monthlyRankColor':'AQUA'}},{},{}]):r=server.identity('abc','Player')
        self.assertEqual((r['rank'],r['plus_color'],r['monthly_color']),('MVP++','DARK_PURPLE','AQUA'))
