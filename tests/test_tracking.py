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
