import unittest
import numpy as np
from context import decide, audit, stable_times
from matchinfo import parse
from memory import register, seeds, learn


class MatchMemory(unittest.TestCase):
    def test_exact_video_only(self):
        names=['4414','8005B','8005','1','2','3']
        page='<iframe src="https://www.youtube.com/embed/abcdefghijk"></iframe>'
        page+=''.join(f'<a href="/team/1/2026">{name}</a>' for name in names)
        page+='<tr><td class="red">28</td><td>Total Fuel Points</td><td class="blue">17</td></tr>'
        self.assertIsNone(parse(page,'abcdefghijz','match'))
        info=parse(page,'abcdefghijk','match')
        self.assertEqual(info['scores']['Total Fuel Points'],[28,17])
        d={}
        register(d,'8005',info)
        self.assertEqual(d['roster'],names)

    def test_partner_conflict_and_no_synthetic_shots(self):
        p=np.array([[1.4,1420,500,100,80]])
        d=dict(rows=np.empty((0,7)),hubs=np.array([[2,1300,400]]),confirmed={1.4},
               memory={'1':p,'2':p},allies=['2'],flights=np.array([[2,1350,300,-110,420,1]]))
        accepted,other=decide(d,'1',p,[1300,400,112],1,[])
        self.assertFalse(accepted)
        self.assertEqual(other[0][14],'other')
        d['flights']=[]
        self.assertEqual(decide(d,'1',p,[1300,400,112],1,[]),([],[]))

    def test_fixed_camera_requires_simultaneous_views(self):
        hub=[[t,600,300,120] for t in range(10)]
        far=[[t,1300,300,120] for t in range(10,30)]
        self.assertEqual(max(stable_times(np.array(hub+far),[600,300,120])),9)
        self.assertEqual(max(stable_times(np.array(hub+far+[[t,1300,300,120] for t in range(10)]),[600,300,120])),29)

    def test_score_never_manufactures_events(self):
        report={'events':[[0]*7+[1]],'otherFlights':[]}
        audit(report,{'match':'x','scores':{'Total Fuel Points':[198,88]}},-1,{})
        self.assertEqual(report['context']['difference'],-87)
        self.assertEqual(len(report['events']),1)

    def test_sparse_bursts_need_same_color(self):
        r=np.array([[t,500,500,85,80,.95,1] for t in [0,.2,.4,4,4.2,4.4]])
        nums=np.full((6,5,11),-10.)
        nums[:,np.arange(5),[9,9,9,5,10]]=-.35
        d=dict(rows=r,nums=nums,roster=['9995','2','3','4','5','6'])
        self.assertTrue(seeds(d,'9995').all())
        r[3:,6]=-1
        self.assertIsNone(seeds(d,'9995'))

    def test_competing_colors(self):
        r=np.array([[t,500+250*k,500,85,80,.95,1-2*k] for t in np.arange(0,2,.2) for k in (0,1)])
        nums=np.full((len(r),5,11),-10.)
        for k in (0,1):
            nums[k:10:2,np.arange(5),[1+k,2,3,4,10]]=0
        d=dict(rows=r,nums=nums,features=np.tile(np.eye(2),(10,1)),patch=np.zeros((len(r),20,28,3)))
        tracks=learn(d,(np.arange(0,2,.2),np.empty((9,0,4))),['1234','2234'],np.array([1,-1]))
        self.assertTrue((tracks['1234'][:,1]==500).all())
        self.assertTrue((tracks['2234'][:,1]==750).all())
        self.assertGreater(tracks['1234'][-1,0],1.5)
