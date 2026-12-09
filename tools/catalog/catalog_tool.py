"""Catalog builder and additive-change guard; Python 3.10+, standard library only."""
from __future__ import annotations
import argparse, hashlib, html, io, json, re, subprocess, sys, urllib.request, urllib.error, zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
ROOT = Path(__file__).resolve().parents[2]
REPO = 'cSAS3/ai2l-cutting-planner'
BASE = 'https://csas3.github.io/ai2l-cutting-planner/'
ALLOWED = {'catalog/catalog.json','catalog/index.html','tools/catalog/baseline.json','tools/catalog/protected_routes.json','tools/catalog/catalog_tool.py','tools/catalog/test_catalog.py','tools/catalog/README.md'}

def require(ok,msg):
    if not ok: raise ValueError(msg)
def load(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
def unique_keys(pairs):
    out={}
    for k,v in pairs:
        require(k not in out, f'duplicate JSON key: {k}')
        out[k]=v
    return out
def safe_path(p):
    require(isinstance(p,str) and re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*',p) and all(x not in ('.','..') for x in p.split('/')),f'unsafe path: {p!r}')
    return p
def route_file(route):
    require(isinstance(route,str),'route must be string')
    return safe_path(route+'index.html' if route.endswith('/') else route)
def sha_blob(b):
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def snapshot_tree_sha(files):
    # Baseline tree contains only mode 100644 blobs and ordinary subdirectories.
    root={}
    for path,meta in files.items():
        node=root
        for part in path.split('/')[:-1]:
            node=node.setdefault(part,{})
            require(isinstance(node,dict),'file/directory conflict: '+path)
        require(path.split('/')[-1] not in node,'file/directory conflict: '+path)
        node[path.split('/')[-1]]=meta['sha']
    def build(node):
        parts=[]
        for k,v in node.items():
            d=isinstance(v,dict);h=build(v) if d else v
            parts.append((k+('/' if d else ''),(('40000' if d else '100644')+' '+k).encode()+b'\0'+bytes.fromhex(h)))
        data=b''.join(x[1] for x in sorted(parts));return hashlib.sha1(b'tree '+str(len(data)).encode()+b'\0'+data).hexdigest()
    return build(root)
def validate(manifest,snap,routes):
    require(manifest.get('schema_version')==1,'unknown schema version')
    require(manifest['repository']==snap['repo']==REPO and manifest['pages_base']==BASE,'repository/base changed')
    require(manifest['snapshot_commit']==snap['commit'] and manifest['snapshot_date']==snap['date'],'snapshot mismatch')
    require(re.fullmatch('[0-9a-f]{40}',snap['commit']) is not None,'invalid commit')
    files=snap['files']
    for p,info in files.items():
        safe_path(p);require(re.fullmatch('[0-9a-f]{40}',info['sha']) and type(info['size']) is int and info['size']>=0,'invalid baseline blob: '+p)
    require(snapshot_tree_sha(files)==snap['tree'],'baseline inventory does not reconstruct pinned Git tree')
    seen=set(); protected={}
    for r in routes:
        path=route_file(r['route']);require(path==r['file'] and path in files,'protected route missing: '+r['route'])
        require(r['route'] not in protected,'duplicate protected route');protected[r['route']]=path
    items=manifest['items'];require(isinstance(items,list) and items,'empty catalog')
    entries=set(); references=set()
    for a in items:
        for k in ('id','title','category','description','license_note'):
            require(isinstance(a[k],str) and a[k].strip(),f'missing {k}')
        require(re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',a['id']) and a['id'] not in seen,'invalid or duplicate id');seen.add(a['id'])
        entry=safe_path(a['entry']);require(entry.endswith('.html') and entry not in entries,'invalid or duplicate entry');entries.add(entry)
        require(route_file(a['route'])==entry and protected.get(a['route'])==entry,'entry route not protected')
        require(isinstance(a['license_files'],list) and a['license_files'],'license source required')
        for p in [entry,a['readme'],a['code'],a['kit'],*a['license_files']]:
            if p is not None:
                safe_path(p);require(p in files,'missing baseline path: '+p);references.add(p)
        if a['kit'] is not None:
            require(a['kit'].endswith('.zip') and protected.get(a['kit'])==a['kit'],'unprotected ZIP')
        if a['article'] is not None:
            u=urlsplit(a['article']);require(u.scheme=='https' and u.netloc=='qiita.com' and re.fullmatch(r'/Seine_A_Shintani/items/[0-9a-f]+',u.path) and not u.query and not u.fragment,'invalid article URL')
    # Require every protected HTML/ZIP file to remain discoverable, not merely present in the tree.
    for p in set(protected.values()):
        if p.endswith('.html'): require(p in entries,'protected entry omitted: '+p)
        if p.endswith('.zip'): require(p in references,'protected ZIP omitted: '+p)
    return {'items':len(items),'baseline_files':len(files),'baseline_bytes':sum(x['size'] for x in files.values()),'protected_routes':len(protected),'referenced_unique_paths':len(references),'entries':len(entries),'kits':sum(a['kit'] is not None for a in items)}

def render(m,preview=False):
    esc=lambda x:html.escape(x,quote=True)
    b=m['pages_base'] if preview else '../'
    gh='https://github.com/'+m['repository']+'/blob/'+m['snapshot_commit']+'/'
    def link(url,label,cls=''):
        return f'<a class="{esc(cls)}" href="{esc(url)}">{esc(label)}</a>'
    cards=[]
    for a in m['items']:
        buttons=[link(b+a['route'],'ブラウザで使う','primary')]
        if a['kit']: buttons.append(link(b+a['kit'],'現行の配布ZIP','secondary'))
        if a['article']: buttons.append(link(a['article'],'Qiita記事','secondary'))
        fixed=[link(gh+a['entry'],'HTMLソース')]
        if a['readme']: fixed.append(link(gh+a['readme'],'README'))
        if a['code']: fixed.append(link(gh+a['code'],'Pythonコード'))
        if a['kit']: fixed.append(link(gh+a['kit'],'ZIPの固定コミット'))
        license_links=' ・ '.join(link(gh+x,Path(x).name) for x in a['license_files'])
        cards.append(f'''<article class="tile" data-category="{esc(a['category'])}" data-id="{esc(a['id'])}"><div class="meta"><span>{esc(a['category'])}</span><code>{esc(a['id'])}</code></div><h2>{esc(a['title'])}</h2><p>{esc(a['description'])}</p><div class="actions">{' '.join(buttons)}</div><div class="fixed"><h3>調査時点のソース</h3><p>{' ・ '.join(fixed)}</p><p class="small">{esc(a['license_note'])}<br>{license_links}</p></div></article>''')
    options=''.join(f'<option>{esc(c)}</option>' for c in sorted({a['category'] for a in m['items']}))
    commit=m['snapshot_commit'];archive=f'https://github.com/{REPO}/archive/{commit}.zip'
    css='''*{box-sizing:border-box}html{color-scheme:light}body{margin:0;background:#f4f6f5;color:#203731;font:16px/1.65 system-ui,-apple-system,"Yu Gothic",Meiryo,sans-serif}main{max-width:1120px;margin:auto;padding:36px 24px 64px}header{border-bottom:1px solid #cddbd5;margin-bottom:22px;padding-bottom:22px}h1{font-size:clamp(28px,4vw,42px);line-height:1.25;letter-spacing:-.03em;margin:8px 0}h2{font-size:21px;line-height:1.4;margin:14px 0 8px}h3{font-size:14px;margin:0 0 6px;color:#415b52}p{margin:0 0 12px}a{color:#155b48;text-underline-offset:3px}a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #c07329;outline-offset:3px}.eyebrow{font-size:12px;font-weight:700;letter-spacing:.12em;color:#37785d}.banner{background:#fff;border:1px solid #cddbd5;border-left:5px solid #28785d;padding:14px 18px;border-radius:8px}.filters{display:flex;align-items:end;gap:12px;flex-wrap:wrap;margin:22px 0}.filters label{display:grid;gap:3px;font-size:13px;font-weight:600}.filters input,.filters select{font:inherit;padding:8px 12px;border:1px solid #9bb3a8;border-radius:6px;background:white;color:inherit;max-width:100%}.filters input{width:330px}.count{margin-left:auto;font-size:14px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.tile{background:#fff;border:1px solid #cddbd5;border-radius:12px;padding:19px;display:flex;flex-direction:column;min-width:0}.tile[hidden]{display:none}.meta{display:flex;justify-content:space-between;gap:6px;align-items:center;flex-wrap:wrap;font-size:12px;color:#416258}.meta span{padding:3px 8px;border-radius:4px;background:#e6f1eb;font-weight:700}code{overflow-wrap:anywhere}.actions{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 17px}.actions a{display:inline-block;text-decoration:none;font-size:14px;border-radius:6px;padding:8px 12px}.primary{color:white;background:#17664e;font-weight:700}.secondary{border:1px solid #a2b9ad;background:white}.fixed{margin-top:auto;padding-top:12px;border-top:1px solid #e1e7e3;font-size:14px;overflow-wrap:anywhere}.small{font-size:12px;color:#4a625a;margin-bottom:0}footer{margin-top:28px;border-top:1px solid #cddbd5;padding-top:17px;font-size:14px}#empty{padding:16px;background:white} @media(max-width:680px){main{padding:22px 14px 40px}.grid{grid-template-columns:1fr}.count{margin-left:0}.filters input{width:100%}.filters label:first-child{width:100%}}'''
    # No fetch/JSON runtime dependency; filtering is optional enhancement. All strings escaped, including href.
    js="""const q=document.querySelector('#q'), cat=document.querySelector('#cat'), cards=[...document.querySelectorAll('.tile')]; function filter(){let n=0;for(const c of cards){const yes=(!cat.value||c.dataset.category===cat.value)&&c.textContent.toLowerCase().includes(q.value.trim().toLowerCase());c.hidden=!yes;if(yes)n++;}document.querySelector('#count').textContent=n+' / '+cards.length+' 件';document.querySelector('#empty').hidden=n!==0;}q.addEventListener('input',filter);cat.addEventListener('change',filter);filter();"""
    state='ローカル試作（リンク先は既存の公開URL）' if preview else '教材の入口と調査時点のソース'
    return f'''<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>新谷研究室｜科学技術教材カタログ</title><style>{css}</style></head><body><main><header><div class="eyebrow">SHINTANI LAB / SCIENCE TOOLKIT</div><h1>科学技術教材カタログ</h1><p>{esc(state)}</p></header><div class="banner"><strong>今使う教材と、過去のソースを区別する。</strong><p>「ブラウザで使う」は更新される現行URLです。「調査時点のソース」は {esc(m['snapshot_date'])} のコミット <code>{commit[:12]}</code> に固定しています。実験・論文で実際に使った版を保証するものではありません。</p>{link('https://github.com/'+REPO+'/tree/'+commit,'固定コミットの全体を見る')} ・ {link(archive,'固定コミットのソースZIP')}<p class="small">公開先の継続性・配布ZIPの中身・個別教材の動作は別途確認が必要です。ライセンスは各教材の文書を確認してください。</p></div><div class="filters"><label>教材を検索<input id="q" type="search" placeholder="例：量子、画像、CSV"></label><label>分野<select id="cat"><option value="">すべて</option>{options}</select></label><div id="count" class="count" aria-live="polite">{len(cards)} / {len(cards)} 件</div></div><p id="empty" hidden>該当する教材はありません。</p><section class="grid" aria-label="教材一覧">{''.join(cards)}</section><footer><p>公開済みの教材URLは変更しない設計です。カタログは独立した入口として追加します。</p>{link('https://github.com/'+REPO,'リポジトリ')} ・ {link('https://arxiv.org/abs/2604.19751','AI to Learn 2.0')}</footer></main><script>{js}</script></body></html>\n'''

def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args])
def verify_git(root,snap):
    # Works both on staged additive overlay and on an already committed candidate.
    require(not ALLOWED.intersection(snap['files']),'initial overlay collides with old tracked path')
    raw=git(root,'ls-tree','-r','-l','-z',snap['commit']).decode('utf-8')
    actual={}
    for record in raw.split('\0'):
        if not record: continue
        meta,path=record.split('\t',1);mode,typ,sha,size=meta.split()
        require(typ=='blob' and mode in ('100644','100755'),'unsupported baseline entry: '+path)
        actual[path]={'sha':sha,'size':int(size)}
    require(actual==snap['files'],'pinned tree mismatch; refresh baseline, do not overwrite')
    require(git(root,'rev-parse',snap['commit']+'^{tree}').decode().strip()==snap['tree'],'baseline tree SHA mismatch')
    require(not git(root,'diff','--name-only','-z'),'unstaged tracked changes; stage reviewed files first')
    changes=git(root,'diff','--name-status','--no-renames','-z',snap['commit'],'--').decode().split('\0')
    require(changes[-1]=='','unexpected git diff output');changes=changes[:-1]
    require(len(changes)%2==0,'unexpected diff output')
    added=set()
    for status,path in zip(changes[::2],changes[1::2]):
        require(status=='A' and path in ALLOWED,f'not additive or outside overlay: {status} {path}');added.add(path)
    require(added==ALLOWED,'overlay file set differs from approved list')
    require(not git(root,'ls-files','--others','--exclude-standard','-z'),'untracked files present; inspect before proceeding')
    return {'baseline_tree_verified':len(actual),'added':sorted(added),'modified_old':0,'deleted_old':0}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None

def inspect_bytes(data,info,route):
    # Compare the byte identity before interpreting the body. A 200 error page fails too.
    require(len(data)==info['size'] and sha_blob(data)==info['sha'],'response differs from pinned Git blob')
    if route.endswith('.zip'):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            require(z.testzip() is None,'ZIP CRC failed')
    return {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'git_blob_sha1':sha_blob(data)}
def live_audit(snap,routes):
    opener=urllib.request.build_opener(NoRedirect());rows=[]
    for r in routes:
        url=BASE+r['route'];info=snap['files'][r['file']]
        row={'url':url,'file':r['file']}
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'Shintani-catalog-link-audit/1.0','Accept-Encoding':'identity','Cache-Control':'no-cache'})
            with opener.open(req,timeout=12) as res:
                require(res.status==200 and res.geturl()==url,'unexpected status or final URL')
                data=res.read(info['size']+1)
                row.update(status=res.status,content_type=res.headers.get('Content-Type'),**inspect_bytes(data,info,r['route']),result='match')
        except (OSError,ValueError,zipfile.BadZipFile,RuntimeError) as e:
            row.update(result='unverified_or_mismatch',detail=str(e))
        rows.append(row)
    return rows

def main():
    ap=argparse.ArgumentParser();ap.add_argument('command',choices=['build','check','live']);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--preview',type=Path);ap.add_argument('--git-check',action='store_true');ap.add_argument('--report',type=Path);a=ap.parse_args();root=a.root.resolve()
    m=load(root/'catalog/catalog.json');s=load(root/'tools/catalog/baseline.json');r=load(root/'tools/catalog/protected_routes.json');report=validate(m,s,r)
    expected=render(m)
    if a.command=='build':
        (root/'catalog/index.html').write_bytes(expected.encode());
        if a.preview: a.preview.write_bytes(render(m,True).encode())
    else:
        require((root/'catalog/index.html').read_bytes()==expected.encode(),'generated HTML stale: run build')
    if a.git_check: report['git']=verify_git(root,s)
    exit_code=0
    if a.command=='live':
        report['live']=live_audit(s,r)
        if any(x['result']!='match' for x in report['live']):exit_code=1
    out=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if a.report:a.report.write_text(out,encoding='utf-8')
    print(out,end='');return exit_code
if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e:
        print(f'FAIL: {e}',file=sys.stderr);sys.exit(1)
