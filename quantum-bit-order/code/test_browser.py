"""Optional Playwright test (Chromium). Run with Python from code/ or project root."""
from pathlib import Path
import random,json
from playwright.sync_api import sync_playwright
from bit_audit import parse_counts,analyze
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1100,'height':900},accept_downloads=True)
    errors=[]; external=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('request',lambda r: external.append(r.url) if r.url.startswith(('http://','https://')) else None)
    try:
        page.goto((root/'bit_order_lab.html').as_uri()); mode='file URL'
    except Exception as e:
        page.close(); page=browser.new_page(viewport={'width':1100,'height':900},accept_downloads=True); page.on('pageerror',lambda e:errors.append(str(e))); page.on('request',lambda r: external.append(r.url) if r.url.startswith(('http://','https://')) else None); page.set_content((root/'bit_order_lab.html').read_text());mode='set_content fallback: '+str(e).splitlines()[0]
    page.wait_for_selector('#marginals tr'); assert page.locator('#decoded').text_content()=='q0=1  q1=0  q2=0'
    page.screenshot(path=str(root/'verification/desktop_preview.png'),full_page=True)
    rng=random.Random(471); cases=0
    for n in range(1,13):
        for _ in range(8):
            m=rng.sample(range(n),n); counts={format(rng.randrange(1<<n),f'0{n}b'):rng.randrange(1,100) for _ in range(20)}
            txt='bitstring,count\n'+'\n'.join(f'{s},{v}' for s,v in counts.items())
            for order in ('msb','lsb'):
                js=page.evaluate('([txt,m,order])=>analyze(parseCounts(txt),mapping(m.join(","),m.length),order)',[txt,m,order])
                assert js==analyze(parse_counts(txt),m,order),(n,m,order)
                cases+=1
    # Real UI paths.
    page.click('#perm'); assert page.locator('#decoded').text_content()=='q0=0  q1=1  q2=0'
    page.click('#infer'); assert page.locator('#probeout').inner_text().endswith('2,0,1')
    page.click('#apply'); assert page.input_value('#mapping')=='2,0,1'
    page.fill('#mapping','0,0,2'); assert page.locator('#export').is_disabled();page.click('#run');assert page.locator('#result').is_hidden();assert page.locator('#error').inner_text()
    page.click('#reset'); assert page.locator('#result').is_visible()
    with page.expect_download() as download: page.click('#export')
    exported=json.loads(Path(download.value.path()).read_text()); assert exported['correct']['p1']==[.8,.35,.15]
    page.set_input_files('#file',str(root/'data/demo_counts.csv'));page.wait_for_function("document.getElementById('export').disabled");page.click('#run');assert page.locator('#shots').inner_text()=='1,000'
    page.set_viewport_size({'width':390,'height':844}); assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.screenshot(path=str(root/'verification/mobile_preview.png'),full_page=True)
    assert not errors,errors;assert not external,external
    print('HTML load mode:',mode);print('Python/JS aggregate comparisons:',cases);print('UI mapping, probe, invalid input, reset, JSON export, local file, mobile width: PASS');print('External HTTP requests:',len(external));print('Uncaught JS errors:',len(errors))
    browser.close()
