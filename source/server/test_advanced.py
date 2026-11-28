import json, tempfile, unittest, os, subprocess, sys
from pathlib import Path
from unittest.mock import patch
import bridge as b
import advanced as a
class AdvancedTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.root=Path(self.t.name)/'project'; self.root.mkdir()
        (self.root/'a.py').write_text('def hello():\n    return 42\n'); (self.root/'b.json').write_text('{"x":1}'); (self.root/'bad.json').write_text('{'); (self.root/'.env').write_text('secret')
        self.cfg=Path(self.t.name)/'config.json'; self.cfg.write_text(json.dumps({'workspace':str(self.root),'tasks':{}})); self.p=patch.object(b,'CONFIG',self.cfg); self.p.start()
    def tearDown(self): self.p.stop(); self.t.cleanup()
    def test_summary(self): self.assertEqual(b.call('project_summary',{})['files_scanned'],3)
    def test_metadata(self): self.assertTrue(b.call('file_metadata',{'path':'a.py'})['is_file'])
    def test_many(self): self.assertEqual(len(b.call('read_many',{'paths':'["a.py","b.json"]'})['results']),2)
    def test_many_limit(self):
        with self.assertRaises(ValueError): b.call('read_many',{'paths':json.dumps(['a.py']*13)})
    def test_many_secret(self):
        with self.assertRaises(ValueError): b.call('read_many',{'paths':'[".env"]'})
    def test_json_valid(self): self.assertTrue(b.call('validate_json',{'path':'b.json'})['valid'])
    def test_json_bad(self): self.assertFalse(b.call('validate_json',{'path':'bad.json'})['valid'])
    def test_ast(self): self.assertEqual(b.call('python_symbols',{'path':'a.py'})['symbols'][0]['name'],'hello')
    def test_diff(self): self.assertIn('+new',b.call('preview_diff',{'path':'a.py','content':'new\n'})['diff']); self.assertIn('hello',(self.root/'a.py').read_text())
    def test_mkdir_denied(self):
        with patch.object(b,'approve',side_effect=PermissionError):
            with self.assertRaises(PermissionError): b.call('make_folder',{'path':'new'})
        self.assertFalse((self.root/'new').exists())
    def test_mkdir_approved(self):
        with patch.object(b,'approve'): b.call('make_folder',{'path':'new'})
        self.assertTrue((self.root/'new').is_dir())
    def test_git_scope(self):
        with self.assertRaises(ValueError): b.call('git_status',{})
    def test_clone_url(self):
        with self.assertRaises(ValueError): b.call('clone_github',{'url':'file:///etc','destination':'new'})
    def test_clone_denied(self):
        with patch.object(b,'approve',side_effect=PermissionError),patch.object(a,'git') as g:
            with self.assertRaises(PermissionError): b.call('clone_github',{'url':'https://github.com/example/test','destination':'new'})
            g.assert_not_called()
    def test_clone_args(self):
        with patch.object(b,'approve'),patch.object(a,'git',return_value={'exit_code':0}) as g:
            b.call('clone_github',{'url':'https://github.com/example/test','destination':'new'})
            self.assertIn('--no-recurse-submodules',g.call_args.args[1]); self.assertIn('--',g.call_args.args[1])
    def test_capture_limit(self):
        with self.assertRaises(ValueError): b.call('capture_window',{'count':7})
    def test_navigation_key_allowlist(self):
        with self.assertRaises(ValueError): b.call('press_window_key',{'key':'WIN+R'})
    def test_ui_nonwindows(self):
        if os.name!='nt':
            with self.assertRaises(RuntimeError): b.call('window_info',{})
    def test_edit_rejects_control_chars(self):
        with self.assertRaises(ValueError): b.call('set_edit_text',{'automation_id':'field','text':'x\n'})
    def test_ads(self):
        with self.assertRaises(ValueError): b.call('read_text',{'path':'a.py:secret'})
    def test_git_local(self):
        import shutil
        if not shutil.which('git'): self.skipTest('Git missing')
        subprocess.run(['git','init','-q',str(self.root)],check=True)
        self.assertEqual(b.call('git_status',{})['exit_code'],0)
        self.assertIn('a.py',b.call('git_status',{})['output'])
    def test_protocol(self):
        p=subprocess.run([sys.executable,str(Path(b.__file__))],input='{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n',capture_output=True,text=True,timeout=10,check=True)
        names=[x['name'] for x in json.loads(p.stdout)['result']['tools']]; self.assertEqual(len(names),40); self.assertEqual(len(set(names)),len(names))
if __name__=='__main__': unittest.main(verbosity=2)
