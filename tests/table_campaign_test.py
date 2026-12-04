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

    def test_completed_contracts_and_favoured_ports(self):
        events = [
            {'cat':'finance','pid':pid,'type':kind,'contract':{'port':port,'fee':10}}
            for pid,kind,port in [
                ('p1','contract_done','manila'), ('p1','contract_done','manila'),
                ('p1','contract_taken','calcutta'), ('p2','contract_done','singapore'),
                ('p1','contract_done','unknown'),
            ]
        ]
        houses, _, _ = harbor_view.stats._walk(events,[{'id':'p1'},{'id':'p2'}])
        self.assertEqual(houses['p1'].completed_contracts,{'manila':2})
        player = self.game.s['players']['p1']
        player['rep'].update(manila=80, shanghai=79)
        routes = [
            {'origin':a,'dest':b,'count':3}
            for a in engine.PORTS for b in engine.PORTS if a != b
        ]
        history = {'me':{'routes':routes,'completed_contracts':{'manila':2,'unknown':1}}}
        with patch.object(harbor_view.stats,'voyage',return_value=history):
            campaign = harbor_view.campaign(self.game,'p1')
            routes.reverse()
            self.assertEqual(campaign,harbor_view.campaign(self.game,'p1'))
        self.assertEqual(campaign['contracts'],{'manila':2})
        self.assertIn('manila',campaign['favoured'])
        self.assertNotIn('shanghai',campaign['favoured'])
        self.assertEqual(len(campaign['routes']),12)

    def test_multiplayer_has_no_campaign(self):
        self.game.s['phase']='lobby'
        self.game.join('Victoria','')
        with patch.object(harbor_view.stats,'voyage') as read:
            feed=harbor_view.view(self.game)
        self.assertNotIn('campaign',feed)
        read.assert_not_called()

if __name__=='__main__': unittest.main()
