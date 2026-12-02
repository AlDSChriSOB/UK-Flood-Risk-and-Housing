"""Optional: pip install playwright; playwright install chromium; python browser_test.py."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
spec={'08-uk-schools':(299,'Huntingdonshire'),'09-uk-ev':(361,'Huntingdonshire'),'10-uk-flood':(296,'Huntingdonshire')}
n,needle=spec[root.name]
runs=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),args=['--no-sandbox'])
    for w,h in [(1280,800),(390,844)]:
        pg=b.new_page(viewport={'width':w,'height':h});errors=[]
        pg.on('pageerror',lambda e:errors.append(str(e)))
        pg.goto((root/'index.html').as_uri())
        assert pg.locator('#rows tr').count()==n
        assert pg.evaluate('document.documentElement.scrollWidth===innerWidth')
        pg.locator('#search').fill(needle)
        assert pg.locator('#rows tr').count()==1
        pg.locator('#search').fill('');pg.locator('#sort').select_option('name')
        a=pg.locator('#rows tr td:first-child').all_text_contents();assert a[0]=='Aberdeen City' if root.name=='09-uk-ev' else a[0]=='Adur'
        with pg.expect_download() as d:pg.get_by_text('Download analysis CSV').click()
        assert d.value.suggested_filename=='data.csv'
        assert not errors
        runs.append({'width':w,'height':h,'searched_sorted_and_downloaded':'passed','rows':n});pg.close()
    (root/'browser_receipt.json').write_text(json.dumps({'browser':b.version,'checks':runs},indent=2)+'\n')
    b.close()
