import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import config
import engine
import harbor_view

class CampaignTests(unittest.TestCase):
    def setUp(self):
        engine.configure(config.defaults())
        self.game=engine.Game(seed=4)
        self.game.join('Anthony','')
        self.game.admin('start',{})

    def test_allowlist_and_no_mutation(self):
        history={'me':{'ports':[{'port':'hongkong','visits':3,'profit':2000}], 'routes':[{'origin':'hongkong','dest':'singapore','count':2,'profit':9000}]}}
        before=copy.deepcopy(self.game.s)
        with patch.object(harbor_view.stats,'voyage',return_value=history):
            campaign=harbor_view.campaign(self.game,'p1')
        self.assertEqual(campaign['visits'],{'hongkong':3})
        self.assertEqual(campaign['routes'],[{'origin':'hongkong','dest':'singapore','count':2}])
        history['me']['routes'][0]['count']=99
        self.assertEqual(campaign['routes'][0]['count'],2)
        self.assertEqual(self.game.s,before)

    def test_missing_history_is_explicit(self):
        with patch.object(harbor_view.stats,'voyage',return_value=None):
            campaign=harbor_view.campaign(self.game,'p1')
        self.assertFalse(campaign['history_available'])
        self.assertEqual(campaign['routes'],[])

    def test_multiplayer_has_no_campaign(self):
        self.game.s['phase']='lobby'
        self.game.join('Victoria','')
        with patch.object(harbor_view.stats,'voyage') as read:
            feed=harbor_view.view(self.game)
        self.assertNotIn('campaign',feed)
        read.assert_not_called()

if __name__=='__main__': unittest.main()
