import json, tempfile, unittest, sys, subprocess, shutil
from pathlib import Path
from unittest.mock import patch, MagicMock
import bridge as b, engine as e, workspace as w, catalog
class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.base=Path(self.tmp.name); self.cfg=self.base/'config.json'; self.a=self.base/'a'; self.z=self.base/'z'; self.a.mkdir(); self.z.mkdir(); (self.a/'main.py').write_text('print(1)\n'); (self.z/'main.py').write_text('print(2)\n'); (self.a/'.env').write_text('secret'); (self.a/'pyproject.toml').write_text('[project]\n'); w.add(self.cfg,'a',self.a); w.add(self.cfg,'z',self.z); self.p=patch.object(b,'CONFIG',self.cfg); self.p.start(); e.MAPS.clear(); e.ROLES.clear(); e.ACTIVE=None
    def tearDown(self): self.p.stop(); e.MAPS.clear(); e.ROLES.clear(); e.ACTIVE=None; self.tmp.cleanup()
    def test_projects(self): self.assertEqual(len(b.call('projects_list',{})['projects']),2)
    def test_explicit_project(self): self.assertEqual(b.call('read_text',{'project':'a','path':'main.py'})['lines'],['print(1)']); self.assertEqual(b.call('read_text',{'project':'z','path':'main.py'})['lines'],['print(2)'])
    def test_unknown_project(self):
        with self.assertRaises(ValueError): b.call('read_text',{'project':'elsewhere','path':'main.py'})
    def test_select(self): self.assertEqual(b.call('project_select',{'id':'a'})['active'],'a'); self.assertEqual(b.call('read_text',{'path':'main.py'})['lines'],['print(1)'])
    def test_map(self): self.assertEqual(b.call('project_map',{'project':'a'})['manifests'],['pyproject.toml']); self.assertEqual(b.call('project_map',{'project':'a'})['files_scanned'],2)
    def test_find(self): self.assertEqual(b.call('project_find',{'project':'a','query':'main'})['matches'][0]['path'],'main.py'); self.assertEqual(b.call('project_find',{'project':'a','query':'.env'})['total'],0)
    def test_refresh(self): b.call('project_map',{'project':'a'}); (self.a/'new.py').write_text('x=1'); self.assertEqual(b.call('project_map',{'project':'a','refresh':1})['files_scanned'],3)
    def test_write_invalidates_map(self):
        b.call('project_map',{'project':'a'})
        with patch.object(b,'approve'): b.call('write_text',{'project':'a','path':'fresh.py','content':'x=1','expected_sha256':'NEW'})
        self.assertEqual(b.call('project_map',{'project':'a'})['files_scanned'],3)
    def test_catalog_count(self): self.assertEqual(len(catalog.INDEX),1500); self.assertEqual(len(set(catalog.INDEX)),1500)
    def test_all_cards(self):
        for id in catalog.INDEX:
            card=catalog.get(id); self.assertEqual(card['id'],id); self.assertIn(card['first_tool'],b.TOOLS); self.assertTrue(card['acceptance']); self.assertTrue(card['focus'])
    def test_catalog_pages(self):
        ids=[]; off=0
        while off is not None:
            r=b.call('catalog_search',{'offset':off,'limit':60}); ids.extend(x['id'] for x in r['items']); off=r['next_offset']
        self.assertEqual(len(set(ids)),1500)
    def test_catalog_search(self): self.assertEqual(b.call('catalog_search',{'query':'rust.'})['total'],50)
    def test_catalog_bad(self):
        with self.assertRaises(ValueError): b.call('catalog_load',{'id':'not-found'})
    def test_mode_count(self): self.assertEqual(len(b.call('workflow_mode',{})['commands']),15)
    def test_role(self):
        r=b.call('role_create',{'name':'reviewer','goal':'review','instructions':'review code','project':'a'}); self.assertFalse(r['executes_independently']); self.assertEqual(b.call('role_read',{'id':r['id']})['project'],'a'); b.call('role_update',{'id':r['id'],'state':'done','log':'no tests run'}); self.assertTrue(b.call('role_remove',{'id':r['id']})['removed'])
    def test_role_limit(self):
        for i in range(10): b.call('role_create',{'name':str(i),'goal':'test','instructions':'test'})
        with self.assertRaises(ValueError): b.call('role_create',{'name':'11','goal':'test','instructions':'test'})
    def test_project_limit(self):
        for i in range(8):
            p=self.base/f'x{i}'; p.mkdir(); w.add(self.cfg,f'x{i}',p)
        p=self.base/'too'; p.mkdir()
        with self.assertRaises(ValueError): w.add(self.cfg,'too',p)
    def test_copy_denied(self):
        with patch.object(b,'approve',side_effect=PermissionError):
            with self.assertRaises(PermissionError): b.call('copy_project_file',{'project':'a','source':'main.py','destination':'copy.py'})
        self.assertFalse((self.a/'copy.py').exists())
    def test_copy_approved(self):
        with patch.object(b,'approve'): b.call('copy_project_file',{'project':'a','source':'main.py','destination':'copy.py'})
        self.assertEqual((self.a/'copy.py').read_bytes(),(self.a/'main.py').read_bytes())
    def test_sandbox_unconfigured(self):
        with self.assertRaises(ValueError): b.call('sandbox_python',{'code':'print(1)'})
    def test_sandbox_missing_docker(self):
        v=json.loads(self.cfg.read_text()); v['projects']['a']['sandbox_image']='python:3.12-slim'; w.save(self.cfg,v)
        with patch.object(shutil,'which',return_value=None):
            with self.assertRaises(RuntimeError): b.call('sandbox_python',{'project':'a','code':'print(1)'})
    def test_image_secret(self):
        with self.assertRaises(ValueError): b.call('read_project_image',{'project':'a','path':'.env'})
    def test_image_approved_mock(self):
        try: from PIL import Image
        except ImportError: self.skipTest('Pillow missing')
        Image.new('RGB',(10,10),'white').save(self.a/'img.png')
        with patch.object(b,'approve'): out=b.call('read_project_image',{'project':'a','path':'img.png'})
        self.assertEqual(out[0]['mimeType'],'image/jpeg')
    def test_real_protocol(self):
        lines='\n'.join(json.dumps({'jsonrpc':'2.0','id':i,'method':m,'params':p}) for i,m,p in [(1,'initialize',{'protocolVersion':'2025-06-18'}),(2,'tools/list',{})])+'\n'; proc=subprocess.run([sys.executable,str(Path(b.__file__))],input=lines,text=True,capture_output=True,timeout=10,check=True); out=[json.loads(x) for x in proc.stdout.splitlines()]; self.assertEqual(len(out[1]['result']['tools']),40); self.assertTrue(all('project' in x['inputSchema']['properties'] for x in out[1]['result']['tools']))
if __name__=='__main__': unittest.main(verbosity=2)
