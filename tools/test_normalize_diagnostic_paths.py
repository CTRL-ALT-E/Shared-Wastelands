import struct
import unittest
from normalize_diagnostic_paths import normalize


def fixture(path,section='.rdata',signed=False,encoding='ascii'):
    data=bytearray(2048);data[:2]=b'MZ';struct.pack_into('<I',data,0x3c,128);data[128:132]=b'PE\0\0'
    struct.pack_into('<HHIIIHH',data,132,0x8664,2,0,0,0,240,0);struct.pack_into('<H',data,152,0x20b)
    if signed:struct.pack_into('<II',data,152+112+32,1900,20)
    for i,(name,offset) in enumerate([('.text',512),('.rdata',1024)]):
        at=152+240+i*40;data[at:at+len(name)]=name.encode();struct.pack_into('<II',data,at+16,512,offset)
    data[512:528]=b'CODE-BYTES-STAY!!'
    at=1100 if section=='.rdata' else 600
    encoded=path.encode(encoding);data[at:at+len(encoded)]=encoded;return bytes(data)


class DiagnosticPaths(unittest.TestCase):
    root='X:/disposable/source'
    path=root+'/src/coop-plugin/third_party/ogre-mygui/include/mygui/MyGUI_Any.h'
    def test_known_label_only_and_idempotent(self):
        original=fixture(self.path);result,report=normalize(original,self.root)
        self.assertEqual(len(result),len(original));self.assertEqual(result[512:1024],original[512:1024]);self.assertNotIn(self.root.encode(),result)
        self.assertIn(b'src/coop-plugin/third_party/ogre-mygui/include/mygui/MyGUI_Any.h',result);self.assertEqual(len(report['edits']),1)
        again,report2=normalize(result,self.root);self.assertEqual(result,again);self.assertFalse(report2['edits'])
    def test_unknown_label_refused(self):
        with self.assertRaises(ValueError):normalize(fixture(self.root+'/runtime.cfg'),self.root)
    def test_executable_path_refused(self):
        with self.assertRaises(ValueError):normalize(fixture(self.path,'.text'),self.root)
    def test_signed_image_refused(self):
        with self.assertRaises(ValueError):normalize(fixture(self.path,signed=True),self.root)
    def test_wide_mygui_diagnostic(self):
        path=self.path.replace('MyGUI_Any.h','MyGUI_Enumerator.h')
        original=fixture(path,encoding='utf-16le');result,report=normalize(original,self.root)
        self.assertNotIn(self.root.encode('utf-16le'),result);self.assertEqual(len(result),len(original));self.assertEqual(result[512:1024],original[512:1024]);self.assertEqual(report['edits'][0]['encoding'],'utf-16le')
    def test_wide_boost_diagnostics(self):
        for name in ['table.hpp','buckets.hpp','unique.hpp']:
            path='X:/disposable/deps/boost_1_60_0/boost/unordered/detail/'+name
            original=fixture(path,encoding='utf-16le');result,report=normalize(original,self.root)
            self.assertNotIn('X:/disposable'.encode('utf-16le'),result);self.assertIn(('boost/unordered/detail/'+name).encode('utf-16le'),result);self.assertEqual(result[512:1024],original[512:1024]);self.assertEqual(len(result),len(original))
    def test_unknown_wide_path_refused(self):
        with self.assertRaises(ValueError):normalize(fixture(self.root+'/unknown.hpp',encoding='utf-16le'),self.root)
    def test_invalid_image_refused(self):
        with self.assertRaises(ValueError):normalize(b'not a PE',self.root)


if __name__=='__main__':unittest.main()
