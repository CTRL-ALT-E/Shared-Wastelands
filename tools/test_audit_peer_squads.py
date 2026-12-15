"""Windows/v100 production-parser regression for the read-only peer squad audit."""
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from audit_peer_squads import audit, ROOT

def i(v): return struct.pack('<i',v)
def text(s):
    b=s.encode('utf-8'); return i(len(b))+b

def record(kind,sid,strings=None,ints=None):
    strings=strings or {}; ints=ints or {}
    b=i(0)+i(kind)+i(1)+text('test')+text(sid)+i(0)
    b+=i(0)+i(0)+i(len(ints))+b''.join(text(k)+i(v) for k,v in ints.items())
    b+=i(0)+i(0)+i(len(strings))+b''.join(text(k)+text(v) for k,v in strings.items())
    return b+i(0)+i(0)+i(0)

def gdc(*records): return i(15)+i(1)+i(len(records))+b''.join(records)

class AuditTests(unittest.TestCase):
    def setUp(self):
        base=ROOT/'build/validation'; base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(prefix='audit-regression-',dir=base)
        self.root=Path(self.temp.name); self.save=self.root/'save'; (self.save/'platoon').mkdir(parents=True)
        self.output=self.root/'report.json'
    def tearDown(self): self.temp.cleanup()
    def seed(self):
        (self.save/'quick.save').write_bytes(gdc(record(37,'faction',{'platoon':'platoon/Peer_1.platoon'}))+b'additional-engine-data')
        for n in range(2):
            (self.save/'platoon'/('Peer_%d.platoon'%n)).write_bytes(gdc(record(36,str(n)+'-INGAME',{'owner faction ID':'coop-p1'},{'handleS':n+1,'handleTYPE':1})))
    def test_reference_identity_trailer_and_no_mutation(self):
        self.seed(); before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in self.save.rglob('*') if p.is_file()}
        r=audit(self.save,self.output)
        self.assertEqual(r['mainRecordReferencedSquads'],['Peer_1'])
        self.assertEqual(r['notReferencedByMainRecords'],[str(Path('platoon/Peer_0.platoon'))])
        self.assertEqual(r['mainTrailerBytesNotInterpreted'],len(b'additional-engine-data'))
        self.assertEqual(r['files'][1]['owners'],['coop-p1'])
        self.assertNotEqual(r['files'][1]['characters'],r['files'][2]['characters'])
        self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in before})
        self.assertEqual(json.loads(self.output.read_text())['unchanged'],True)
    def test_truncated_platoon_refused(self):
        self.seed(); p=self.save/'platoon/Peer_0.platoon'; p.write_bytes(p.read_bytes()[:-1])
        with self.assertRaises(RuntimeError): audit(self.save,self.output)
        self.assertFalse(self.output.exists())
    def test_trailing_bytes_on_platoon_refused(self):
        self.seed(); p=self.save/'platoon/Peer_0.platoon'; p.write_bytes(p.read_bytes()+b'not-engine-data')
        with self.assertRaises(RuntimeError): audit(self.save,self.output)
    def test_output_inside_save_refused(self):
        self.seed()
        with self.assertRaises(ValueError): audit(self.save,self.save/'report.json')
        self.assertFalse((self.save/'report.json').exists())
    def test_missing_inputs_refused(self):
        with self.assertRaises(ValueError): audit(self.save,self.output)
        self.assertFalse(self.output.exists())

if __name__=='__main__': unittest.main()
