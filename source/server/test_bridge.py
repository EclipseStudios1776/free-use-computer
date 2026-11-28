import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import bridge
class TestBridge(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.root=Path(self.t.name); self.config=self.root/'config.json'; self.project=self.root/'project'; self.project.mkdir(); (self.project/'main.py').write_text('print(42)\n# example\n'); (self.project/'.env').write_text('secret'); self.config.write_text(json.dumps({'workspace':str(self.project),'tasks':{}})); self.p=patch.object(bridge,'CONFIG',self.config); self.p.start()
    def tearDown(self): self.p.stop(); self.t.cleanup()
    def test_status(self): self.assertTrue(bridge.call('status',{})['configured'])
    def test_list(self): self.assertEqual([x['path'] for x in bridge.call('list_files',{})['files']],['main.py'])
    def test_read(self): self.assertEqual(bridge.call('read_text',{'path':'main.py'})['lines'][0],'print(42)')
    def test_search(self): self.assertEqual(len(bridge.call('search_text',{'query':'example'})['hits']),1)
    def test_traversal(self):
        with self.assertRaises(ValueError): bridge.call('read_text',{'path':'../config.json'})
    def test_secret(self):
        with self.assertRaises(ValueError): bridge.call('read_text',{'path':'.env'})
    def test_write_denied(self):
        with patch.object(bridge,'approve',side_effect=PermissionError):
            with self.assertRaises(PermissionError): bridge.call('write_text',{'path':'new.py','content':'x=1','expected_sha256':'NEW'})
        self.assertFalse((self.project/'new.py').exists())
    def test_write_approved_mock(self):
        with patch.object(bridge,'approve'): bridge.call('write_text',{'path':'new.py','content':'x=1','expected_sha256':'NEW'})
        self.assertEqual((self.project/'new.py').read_text(),'x=1')
    def test_unknown_task(self):
        with self.assertRaises(ValueError): bridge.call('run_task',{'name':'arbitrary'})
    def test_mcp(self): self.assertEqual(len(bridge.respond({'id':1,'method':'tools/list'})['result']['tools']),40)
if __name__=='__main__': unittest.main(verbosity=2)
