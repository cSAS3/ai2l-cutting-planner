"""Check CSV file errors, competing reads and restoration in a real local browser.

Requires Playwright. Example: python code/test_file_input.py --executable /path/to/chrome
"""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--executable", help="Chrome or Chromium executable")
parser.add_argument("--headed", action="store_true", help="Open a desktop browser window")
args = parser.parse_args()
csv_a = "bitstring,count\n001,7"
csv_b = "bitstring,count\n010,11"

def select_delayed(page):
    page.evaluate("""() => {
        const file = new File(["delayed"], "slow.csv", {type:"text/csv"});
        file.text = () => new Promise((resolve, reject) => {
            window.finishRead = resolve;
            window.failRead = () => reject(new Error("old failed read"));
        });
        const transfer = new DataTransfer();
        transfer.items.add(file);
        const field = document.getElementById("file");
        field.files = transfer.files;
        field.dispatchEvent(new Event("change"));
    }""")
    page.wait_for_function("typeof window.finishRead === 'function'")

def upload(page, name, data):
    page.locator("#file").set_input_files({"name": name, "mimeType": "text/csv", "buffer": data})

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=args.executable, headless=not args.headed, chromium_sandbox=True)
    context = browser.new_context(offline=True, accept_downloads=True)
    page = context.new_page()
    errors = []
    network = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: network.append(r.url) if r.url.startswith(("http:", "https:")) else None)
    page.goto((root / "bit_order_lab.html").as_uri())
    page.locator("#marginals tr").first.wait_for()
    assert page.url.startswith("file:")
    example = page.locator("#counts").input_value()
    assert not page.locator("#export").is_disabled()

    upload(page, "oversize.csv", b"x" * 2_000_001)
    assert "2 MB" in page.locator("#error").inner_text()
    assert page.locator("#result").is_hidden() and page.locator("#export").is_disabled()
    assert page.locator("#file").input_value() == ""
    upload(page, "valid.csv", csv_a.encode())
    page.wait_for_function("document.getElementById('counts').value.endsWith('001,7')")
    page.locator("#run").click()
    assert page.locator("#shots").inner_text() == "7" and not page.locator("#export").is_disabled()
    print("PASS oversize file invalidates old result, valid upload restores export")

    # The reset must win even if an older read finishes or raises afterward.
    for fail in (False, True):
        select_delayed(page)
        page.locator("#reset").click()
        if fail:
            page.evaluate("() => window.failRead()")
        else:
            page.evaluate("(v) => window.finishRead(v)", csv_b)
        page.evaluate("() => new Promise(resolve => setTimeout(resolve,0))")
        assert page.locator("#counts").input_value() == example
        assert page.locator("#shots").inner_text() == "1,000" and not page.locator("#export").is_disabled()
        assert "old failed read" not in page.locator("#error").inner_text()
    print("PASS reset supersedes delayed successful and failed reads")

    page.locator("#probes").fill("001\n010\n100")
    page.locator("#infer").click()
    assert not page.locator("#apply").is_disabled()
    page.locator("#reset").click()
    assert page.locator("#probes").input_value() == "100\n001\n010"
    assert page.locator("#apply").is_disabled() and not page.locator("#probeout").inner_text()
    print("PASS reset restores one-hot probe inputs and clears inferred mapping")

    select_delayed(page)
    upload(page, "newer.csv", csv_b.encode())
    page.wait_for_function("document.getElementById('counts').value.endsWith('010,11')")
    page.evaluate("(v) => window.finishRead(v)", csv_a)
    page.evaluate("() => new Promise(resolve => setTimeout(resolve,0))")
    page.locator("#run").click()
    assert page.locator("#shots").inner_text() == "11"
    select_delayed(page)
    page.locator("#counts").fill(csv_a)
    page.evaluate("(v) => window.finishRead(v)",csv_b)
    page.evaluate("() => new Promise(resolve => setTimeout(resolve,0))")
    page.locator("#run").click()
    assert page.locator("#shots").inner_text() == "7"
    assert not network and not errors
    print("PASS a newer upload and manual CSV edits supersede earlier reads; zero external requests or page errors")
    browser.close()
