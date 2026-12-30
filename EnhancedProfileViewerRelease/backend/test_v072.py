import unittest
from unittest.mock import patch
import details
class ModelTests(unittest.TestCase):
    def test_exact_model(self):
        with patch.object(details,'official_items',return_value={'TEST':{'item_model':'minecraft:stick'}}):
            r=details.item_row({'id':'minecraft:paper','components':{'minecraft:custom_data':{'id':'TEST'},'minecraft:item_model':'hypixel_skyblock:item/test','minecraft:custom_model_data':{'floats':[1.5],'flags':[1],'strings':['x'],'colors':[123]}}},'Gear')
        self.assertEqual(r['item_model'],'hypixel_skyblock:item/test');self.assertEqual(r['base_item'],'paper');self.assertEqual(r['custom_model_data']['strings'],['x'])
    def test_catalog(self):
        with patch.object(details,'official_items',return_value={'TEST':{'item_model':'hypixel_skyblock:item/equipment/test'}}):
            r=details.item_row({'id':339,'tag':{'ExtraAttributes':{'id':'TEST'}}},'Gear')
        self.assertEqual(r['item_model'],'hypixel_skyblock:item/equipment/test');self.assertEqual(r['skyblock_id'],'TEST')
    def test_legacy_model(self):
        r=details.item_row({'id':339,'tag':{'ItemModel':'minecraft:diamond','CustomModelData':42}},'Gear')
        self.assertEqual(r['item_model'],'minecraft:diamond');self.assertEqual(r['custom_model_data'],{'floats':[42.0]})
