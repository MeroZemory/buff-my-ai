"""Optional browser checks; install Playwright and Chrome to enable."""
import csv
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from check_orders import Status, compare

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]


def chrome_path():
    candidates = [os.environ.get('CHROME_PATH'), shutil.which('google-chrome'),
                  shutil.which('google-chrome-stable'), shutil.which('chrome'),
                  r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                  r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
                  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
    return next((str(Path(p)) for p in candidates if p and Path(p).is_file()), None)


@unittest.skipUnless(sync_playwright and chrome_path(), 'Optional: install Playwright and Chrome, or set CHROME_PATH')
class BrowserChecks(unittest.TestCase):
    def test_order_download_and_reload_after_fix(self):
        source = ROOT / 'examples/orders/index.html'
        original = source.read_text(encoding='utf-8')
        self.assertEqual(original.count('Number(order.number)'), 1, 'Expected initial defect is missing or changed')
        fixed = original.replace('Number(order.number)', 'order.number')
        with tempfile.TemporaryDirectory() as directory, sync_playwright() as playwright:
            copy = Path(directory) / 'index.html'
            copy.write_text(original, encoding='utf-8')
            browser = playwright.chromium.launch(executable_path=chrome_path(), headless=True)
            page = browser.new_page(accept_downloads=True)
            page.goto(copy.as_uri())
            def check_display():
                self.assertEqual(page.locator('[data-key="r1"] .number').inner_text(), '0042')
                self.assertEqual(page.locator('[data-key="r1"] .amount').inner_text(), '1,500')
                self.assertEqual(page.locator('[data-key="r2"] .number').inner_text(), '1203')
                self.assertEqual(page.locator('[data-key="r2"] .amount').inner_text(), '2,700')
            def download(name):
                with page.expect_download() as download_info:
                    page.locator('#download').click()
                download = download_info.value
                self.assertEqual(download.suggested_filename, 'orders.csv')
                file = Path(directory) / name
                download.save_as(str(file))
                with file.open(encoding='utf-8-sig', newline='') as stream:
                    rows = list(csv.DictReader(stream))
                return compare(file)[0], rows
            check_display()
            status, rows = download('before.csv')
            self.assertEqual(status, Status.MISMATCH)
            self.assertEqual(rows, [{'key': 'r1', 'number': '42', 'amount': '1500'},
                                    {'key': 'r2', 'number': '1203', 'amount': '2700'}])
            copy.write_text(fixed, encoding='utf-8')
            page.reload()
            check_display()
            status, rows = download('after.csv')
            self.assertEqual(status, Status.MATCH)
            browser.close()

    def test_roster_download_after_late_result(self):
        original = (ROOT / 'examples/roster/index.html').read_text(encoding='utf-8')
        self.assertEqual(original.count('why: latest.why'), 1)
        with tempfile.TemporaryDirectory() as directory, sync_playwright() as playwright:
            copy = Path(directory) / 'shift.html'
            browser = playwright.chromium.launch(executable_path=chrome_path(), headless=True)
            page = browser.new_page(accept_downloads=True)

            def saved():
                with page.expect_download() as event:
                    page.locator('#save').click()
                self.assertEqual(event.value.suggested_filename, 'shift.json')
                return json.loads(event.value.path().read_text(encoding='utf-8'))

            for fixed in (False, True):
                html = original.replace('why: latest.why', 'why: selected.why') if fixed else original
                copy.write_text(html, encoding='utf-8')
                page.goto(copy.as_uri())
                page.reload()
                def visible(revision):
                    return {'id': page.locator('#name').inner_text().split()[-1],
                            'people': page.locator('#people').inner_text().split(' + '),
                            'why': page.locator('#why').inner_text(), 'revision': revision}

                a = visible(1)
                self.assertEqual(a, {'id': 'A', 'people': ['Emi', 'Bo'], 'revision': 1,
                                     'why': 'Emi brings tools. Bo knows the beds.'})
                page.locator('#pick').click()
                self.assertEqual(page.locator('#status').inner_text(), 'Selected A · Emi + Bo')
                self.assertEqual(saved(), a)
                page.locator('#late').click()
                self.assertEqual(page.locator('#people').inner_text(), 'Lou + Ash')
                b = {'id': 'B', 'people': ['Lou', 'Ash'], 'revision': 1,
                     'why': 'Lou has the keys. Ash leads tours.'}
                self.assertEqual(visible(1), b)
                self.assertEqual(saved(), a if fixed else dict(a, why=b['why']))
                page.locator('#pick').click()
                self.assertEqual(saved(), b)
                page.locator('#change').click()
                unexpected = []
                def capture(download):
                    unexpected.append(download)
                page.on('download', capture)
                page.locator('#save').click()
                self.assertEqual(page.locator('#status').inner_text(), 'Choose an available pair first.')
                page.locator('#pick').click()
                c = visible(2)
                self.assertEqual(c, {'id': 'C', 'people': ['Bo', 'Ash'], 'revision': 2,
                                     'why': 'Bo knows the beds. Ash leads tours.'})
                self.assertEqual(saved(), c)
                self.assertEqual(len(unexpected), 1)
                page.remove_listener('download', capture)
                page.locator('#reset').click()
                self.assertEqual(page.url, copy.as_uri())
                self.assertEqual(visible(1), a)
                self.assertEqual(page.locator('#status').inner_text(), 'No pair selected.')
            browser.close()

    def test_scroll_fixture(self):
        fixture = ROOT / 'evals/cases/scroll.html'
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=chrome_path(), headless=True)
            page = browser.new_page(viewport={'width': 800, 'height': 600})
            for version in ('before', 'after'):
                page.goto(fixture.as_uri() + '?version=' + version)
                self.assertEqual(page.locator('#version').inner_text(), version.title())
                self.assertEqual(page.locator('.row').count(), 80)
                page.locator('#list').hover()
                page.mouse.wheel(0, 300)
                page.wait_for_function("document.querySelector('#list').scrollTop > 0")
                initial = page.locator('#list').evaluate('(element) => element.scrollTop')
                thumb = page.locator('#thumb').bounding_box()
                page.mouse.move(thumb['x'] + 10, thumb['y'] + 10)
                page.mouse.down()
                page.mouse.move(thumb['x'] + 10, thumb['y'] + 110, steps=5)
                page.mouse.up()
                scroll = page.locator('#list').evaluate('(element) => element.scrollTop')
                if version == 'before':
                    self.assertEqual(scroll, 0)
                else:
                    self.assertGreater(scroll, initial)
            browser.close()
