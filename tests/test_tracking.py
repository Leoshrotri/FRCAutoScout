"""Run with PYTHONPATH=auto python -m unittest discover -s tests."""
import unittest
import numpy as np
from identity import attribute, corroborated, recover, separate_views
from fuel import arcs


class Tracking(unittest.TestCase):
    def test_isolated_and_distant_reads(self):
        rows = np.array([[0,100,300],[.2,110,301],[.3,800,400],[3,100,300]])
        self.assertEqual(corroborated(rows, np.ones(4,bool)).tolist(), [True,True,False,False])

    def test_split(self):
        rows = np.array([[t,100,y] for t in range(40) for y in [500,950]])
        d = {key:rows for key in ('rows','features','patch','nums','hubs')}
        separate_views(d)
        self.assertTrue(np.all(d['rows'][:,2]==500))
        self.assertTrue(np.all(d['aux']['rows'][:,2]==950))

    def test_static_yellow(self):
        image = np.zeros((320,720),np.uint8)
        image[120:140,330:355]=200
        self.assertEqual(arcs([image]*45,0,[650,400,112],1),[])

    def test_contested_launch(self):
        path = np.array([[1.4,1420,500,100,80]])
        d = dict(rows=np.empty((0,7)),hubs=np.array([[2,1300,400]]),confirmed={1.4})
        args = (d,path,[1300,400,112],[[2,1350,300,-110,420,1]],1)
        self.assertEqual(len(attribute(*args)),1)
        d['partners']=[(path,{1.4})]
        self.assertEqual(attribute(*args),[])

    def test_bounded_interpolation(self):
        d = dict(rows=np.empty((0,7)),nums=np.empty((0,5,11)))
        path = np.array([[0.,1400,500,90,80],[1.,1405,502,90,80],[8.,1400,500,90,80]])
        p = recover(d,path,['254'],1,[1300,400,112])
        self.assertGreater(len(p),3)
        self.assertFalse(np.any((p[:,0]>1)&(p[:,0]<8)))

    def test_texture_without_number(self):
        from multiview import advance
        box=np.array([100.,100.,80.,60.])
        xy=np.array([[91,99],[105,108],[109,87],[104,104],[99,101]])
        links=np.hstack([xy,xy+[14,-4]])
        moved=advance(box,links,True)
        np.testing.assert_allclose(moved[:2],[114,96])
        np.testing.assert_allclose(advance(moved,links,False),box)
        self.assertIsNone(advance(box,links[:2],True))

    def test_synchronized_calibration(self):
        from multiview import calibrate
        rng=np.random.default_rng(42)
        xy=rng.uniform([1300,910],[1750,990],(40,2))
        labels=np.zeros((40,5,11))
        for j,k in enumerate([4,4,1,4,10]):labels[:,j,k]=1
        def view(points):
            return dict(rows=np.column_stack([np.arange(40),points]),nums=labels)
        d=view(xy*.5+[650,20])
        d['aux']=view(xy)
        models=calibrate(d)
        self.assertEqual(len(models),1)
        np.testing.assert_allclose(models[0][1]@[1400,950,1],[1350,495],atol=.01)

    def test_simultaneous_streams(self):
        from streams import clusters
        rows=np.array([[t,x,v,-710,800,12] for t in np.arange(0,1,.05)
                       for x,v in [(1800,-80),(1900,-500)]])
        groups=clusters(rows)
        self.assertEqual(len(groups),2)
        self.assertTrue(all(np.ptp(g[:,2])==0 for g in groups))

    def test_descent_without_evidence_is_not_a_team_shot(self):
        from streams import analyze_streams
        labels=np.zeros((5,5,11));labels[:,:,10]=1
        rows=np.array([[i/5,1500,900,60,55,.7,1] for i in range(5)])
        view=dict(rows=rows,nums=labels)
        down=np.array([[1+i/5,1500,30,-650,750,14] for i in range(5)])
        empty=np.empty((0,6))
        out=analyze_streams(view,'2910',1,[1460,250,200],empty,view,empty,down)
        self.assertFalse(out['events'])
        self.assertEqual(len(out['otherFlights']),5)

    def test_rise_only_keeps_unknown_result(self):
        from streams import align_frames
        e=[1,1550,100,-200,600,.5,1.5,0,1,7,1,0,'','rise','track']
        report={'events':[e],'otherFlights':[]}
        align_frames(report,{},[1460,250,200])
        self.assertIsNone(e[7])
        self.assertEqual(e[15],'unknown')

    def test_rim_evidence_corrects_projection(self):
        from streams import align_frames
        e=[1,1460,100,0,640,.5,1.5,0,1,7,1,1,'','paired','track']
        report={'events':[e],'otherFlights':[]}
        points={k:np.array([[1460,264+10*(k-90)]]) for k in range(84,91)}
        align_frames(report,points,[1460,250,200])
        self.assertEqual((e[7],e[15]),(1,'inside'))

    def test_close_distinct_tracks_survive_merge(self):
        from streams import merge
        a=[(60,x,275,-300,-700,700,10,{(i,x) for i in range(10)}) for x in (1600,1620)]
        self.assertEqual(len(merge(a+[a[0]],-1)),2)
