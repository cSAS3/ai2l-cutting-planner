"""Run: python -B tools/catalog/test_catalog.py. No network; git required for local guard fixture."""
import copy, io, json, subprocess, tempfile, unittest, zipfile
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
import catalog_tool as c
ROOT=c.ROOT
M=c.load(ROOT/'catalog/catalog.json');S=c.load(ROOT/'tools/catalog/baseline.json');R=c.load(ROOT/'tools/catalog/protected_routes.json')
class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a': self.links.append(dict(attrs)['href'])
class TestCatalog(unittest.TestCase):
    def test_01_real_inventory(self):
        self.assertEqual(c.validate(M,S,R),dict(items=5,baseline_files=74,baseline_bytes=8228245,protected_routes=21,referenced_unique_paths=22,entries=5,kits=2))
        self.assertEqual(c.snapshot_tree_sha(S['files']),S['tree'])
    def test_02_tree_tamper(self):
        s=copy.deepcopy(S);s['files']['cutting_planner.html']['sha']='0'*40
        with self.assertRaisesRegex(ValueError,'reconstruct'):c.validate(M,s,R)
    def test_03_missing_entry(self):
        m=copy.deepcopy(M);m['items'][0]['entry']='missing.html';m['items'][0]['route']='missing.html'
        with self.assertRaises(ValueError):c.validate(m,S,R)
    def test_04_duplicate_id(self):
        m=copy.deepcopy(M);m['items'][1]['id']=m['items'][0]['id']
        with self.assertRaisesRegex(ValueError,'duplicate id'):c.validate(m,S,R)
    def test_05_missing_card(self):
        m=copy.deepcopy(M);m['items'].pop()
        with self.assertRaisesRegex(ValueError,'entry omitted'):c.validate(m,S,R)
    def test_06_missing_kit(self):
        m=copy.deepcopy(M);m['items'][2]['kit']=None
        with self.assertRaisesRegex(ValueError,'ZIP omitted'):c.validate(m,S,R)
    def test_07_unprotected_route(self):
        r=copy.deepcopy(R);r.pop(0)
        with self.assertRaisesRegex(ValueError,'not protected'):c.validate(M,S,r)
    def test_08_unsafe_paths(self):
        for path in ('../x','a/../b','/a','a\\b','a//b','a%2fb','a?x','https://x','javascript:alert(1)'):
            with self.subTest(path=path),self.assertRaises(ValueError):c.safe_path(path)
    def test_09_bad_url(self):
        m=copy.deepcopy(M);m['items'][0]['article']='javascript:alert(1)'
        with self.assertRaisesRegex(ValueError,'article URL'):c.validate(m,S,R)
    def test_10_duplicate_keys(self):
        with self.assertRaisesRegex(ValueError,'duplicate JSON key'):json.loads('{"x":1,"x":2}',object_pairs_hook=c.unique_keys)
    def test_11_relative_routes(self):
        p=Links();p.feed(c.render(M));links=p.links
        resolved=[urljoin(c.BASE+'catalog/',u) for u in links]
        for a in M['items']:
            self.assertIn(c.BASE+a['route'],resolved)
            if a['kit']:self.assertIn(c.BASE+a['kit'],resolved)
            self.assertIn(f'https://github.com/{c.REPO}/blob/{S["commit"]}/'+a['entry'],resolved)
        p=Links();p.feed(c.render(M,True));self.assertTrue(all(x.startswith('https://') for x in p.links))
    def test_12_escape(self):
        m=copy.deepcopy(M);m['items'][0]['title']='<script>alert(1)</script>&"'
        text=c.render(m);self.assertNotIn('<script>alert(1)</script>',text);self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;',text)
    def test_13_static_matches(self):
        self.assertEqual((ROOT/'catalog/index.html').read_bytes(),c.render(M).encode())
    def test_14_live_body_identity(self):
        good=b'<html>expected</html>';meta={'size':len(good),'sha':c.sha_blob(good)}
        self.assertEqual(c.inspect_bytes(good,meta,'a.html')['bytes'],len(good))
        with self.assertRaisesRegex(ValueError,'differs'):c.inspect_bytes(b'X'*len(good),meta,'a.html')
        with self.assertRaisesRegex(ValueError,'differs'):c.inspect_bytes(b'<html>404</html>',meta,'a.html')
    def test_15_zip_crc(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w',compression=zipfile.ZIP_STORED) as z:z.writestr('a.txt',b'UNIQUE_TEST_BYTES')
        good=b.getvalue();bad=good.replace(b'UNIQUE_TEST_BYTES',b'UNIQUE_TEST_BXTES')
        self.assertEqual(c.inspect_bytes(good,{'size':len(good),'sha':c.sha_blob(good)},'x.zip')['bytes'],len(good))
        with self.assertRaisesRegex(ValueError,'ZIP CRC failed'):c.inspect_bytes(bad,{'size':len(bad),'sha':c.sha_blob(bad)},'x.zip')
    def test_16_git_guard_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def g(*args):return subprocess.check_output(['git','-C',d,*args],stderr=subprocess.STDOUT).decode().strip()
            g('init','-q');g('config','user.name','Local test');g('config','user.email','test@example.invalid');g('config','core.autocrlf','false')
            (root/'old.html').write_bytes(b'old content');g('add','old.html');g('commit','-qm','baseline')
            sha=g('rev-parse','HEAD');tree=g('rev-parse','HEAD^{tree}')
            snap=dict(commit=sha,tree=tree,files={'old.html':{'sha':c.sha_blob(b'old content'),'size':11}})
            for f in c.ALLOWED:
                p=root/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'test')
            g('add','catalog','tools/catalog');res=c.verify_git(root,snap);self.assertEqual(len(res['added']),len(c.ALLOWED))
            (root/'old.html').write_bytes(b'changed');g('add','old.html')
            with self.assertRaisesRegex(ValueError,'not additive'):c.verify_git(root,snap)
            g('restore','--source=HEAD','--staged','--worktree','old.html');g('rm','old.html')
            with self.assertRaisesRegex(ValueError,'not additive'):c.verify_git(root,snap)
            g('restore','--source=HEAD','--staged','--worktree','old.html')
            (root/'extra.txt').write_text('extra');g('add','extra.txt')
            with self.assertRaisesRegex(ValueError,'outside overlay'):c.verify_git(root,snap)
            g('rm','--cached','extra.txt');(root/'extra.txt').unlink();self.assertEqual(c.verify_git(root,snap)['modified_old'],0)
            g('commit','-qm','add catalog');self.assertEqual(len(c.verify_git(root,snap)['added']),len(c.ALLOWED))
if __name__=='__main__':unittest.main(verbosity=2)
