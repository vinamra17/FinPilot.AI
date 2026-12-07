import unittest
import pipeline as p
import uuid

class Tests(unittest.TestCase):
    def setUp(self):
        self.db=p.connect(':memory:'); self.token=p.member(self.db)
        self.row=dict(id=str(uuid.uuid4()),member=self.token,day='2026-01-01',category='food',cents=1234,kind='expense',email='private@example.com')
    def tearDown(self): self.db.close()
    def test_duplicate(self):
        self.assertEqual(p.enqueue(self.db,[self.row,self.row])['duplicate'],1)
        p.process(self.db); self.assertEqual(self.db.execute('SELECT COUNT(*) FROM transactions').fetchone()[0],1)
    def test_invalid(self):
        self.row['cents']=-1; self.assertEqual(p.enqueue(self.db,[self.row])['rejected'],1)
    def test_retry_replay(self):
        p.enqueue(self.db,[self.row]); p.process(self.db,1,True)
        self.assertEqual(tuple(self.db.execute('SELECT status,attempts FROM events').fetchone()),('failed',3))
        p.replay(self.db); p.process(self.db); self.assertEqual(self.db.execute('SELECT status FROM events').fetchone()[0],'processed')
    def test_revoke(self):
        p.enqueue(self.db,[self.row]); p.process(self.db); p.consent(self.db,self.token,False)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM transactions').fetchone()[0],0)
        self.assertIsNone(self.db.execute('SELECT cents FROM events').fetchone()[0]); self.assertEqual(p.enqueue(self.db,[self.row])['rejected'],1)
    def test_privacy(self):
        p.enqueue(self.db,[self.row]); p.process(self.db)
        self.assertNotIn('private@example.com',' '.join(self.db.iterdump())); self.assertEqual(len(p.aggregate_export(self.db).splitlines()),1)
    def test_batch(self):
        p.demo(self.db,20); self.assertEqual(p.process(self.db,5),5); self.assertEqual(self.db.execute("SELECT COUNT(*) FROM events WHERE status='queued'").fetchone()[0],15)
    def test_export(self):
        for i in range(3):
            row=dict(self.row,id=str(uuid.uuid4()),member=p.member(self.db)); p.enqueue(self.db,[row])
        p.process(self.db); self.assertIn('37.02',p.aggregate_export(self.db))
if __name__=='__main__': unittest.main()
