const assert = require('node:assert/strict');
const fs = require('node:fs');
const { chromium } = require(process.env.QA_PLAYWRIGHT || 'playwright');
const origin = process.env.QA_ORIGIN;
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert.ok(!['8000', '8001'].includes(new URL(origin).port));
const output = process.argv[2];
fs.mkdirSync(output, {recursive:true});

(async () => {
  const browser = await chromium.launch({executablePath:process.env.QA_CHROME});
  try {
    for (const width of [1440, 834, 390]) {
      const context = await browser.newContext({ viewport:{width,height:width === 390 ? 844 : 900}, reducedMotion:'reduce' });
      await context.route('**/*', r => new URL(r.request().url()).origin === origin ? r.continue() : r.abort());
      const page = await context.newPage();
      page.setDefaultTimeout(7000);
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      const btn = name => page.getByRole('button',{name,exact:true});
      const link = name => page.getByRole('link',{name,exact:true});
      const search = page.getByLabel('Search deposits');
      const rows = page.locator('.deposit-v4-table-scroll tbody tr');
      const details = page.locator('.deposit-v4-detail');
      const fit = async label => {
        await page.screenshot({path:output + '/deposits-' + label + '-' + width + '.png'});
        const clipped = await page.evaluate(() => [...document.querySelectorAll(
          'html,.deposit-v4-page,.deposit-v4-workspace,.deposit-v4-table-card,.deposit-v4-detail,.deposit-v4-table-toolbar,.deposit-v4-table-footer,.deposit-v4-table-scroll,.deposit-v4-actions,.deposit-v4-person-card'
        )].filter(x => x.scrollWidth > x.clientWidth + 2).map(x => [x.className,x.scrollWidth,x.clientWidth]));
        assert.deepEqual(clipped, [], label + width + JSON.stringify(clipped));
      };
      const download = async target => {
        const [file] = await Promise.all([page.waitForEvent('download'),target.click()]);
        return fs.readFileSync(await file.path(),'utf8');
      };
      const url = origin + '/ops/deposits/';
      await page.goto(url);
      await page.locator('[name=username]').fill('guest-manager');
      await page.locator('[name=password]').fill('Synthetic-Guest-Only-749!');
      const endpoint = origin + '/api/ops/deposits/';
      await page.route(endpoint, route => route.abort());
      await btn('Log in').click();
      await btn('Retry').waitFor();
      await page.unroute(endpoint);
      await btn('Retry').click();
      await search.waitFor();
      await fit('ledger');
      await btn('Refresh').click();
      await btn('Refresh').waitFor();
      assert.equal(await rows.count(), 10);
      const table = page.getByRole('region',{name:'Deposits table'});
      assert.ok(await table.evaluate(e=>e.scrollHeight > e.clientHeight));
      await btn('Next page').click();
      assert.equal(await btn('2').getAttribute('aria-current'),'page');
      await btn('Previous page').click();
      await btn('3').click();
      for (const size of [25,50,100,10]) {
        await page.getByLabel('Rows per page').selectOption(String(size));
        await page.waitForFunction(n=>document.querySelectorAll('.deposit-v4-table-scroll tbody tr').length===n,Math.min(44,size));
        assert.equal(await rows.count(),Math.min(44,size));
      }
      await page.getByLabel('Hold type').selectOption('damage');
      await page.getByLabel('Filter deposits by status').selectOption('new');
      const csv = await download(btn('Export'));
      assert.equal(csv.split('\n').length,27);
      assert.ok(csv.includes("'=Synthetic"));
      await rows.first().click();
      await link('View payments workspace').click();
      await page.waitForURL('**/ops/payments/');
      await btn('Back').click();
      await search.waitFor();
      await search.fill('unknown@example.invalid');
      await page.getByText('No matching holds.').waitFor();
      assert.ok(await btn('Export').isDisabled());
      await btn('Clear').click();
      await btn('Filters').click();
      const due = page.getByRole('checkbox',{name:/Capture due/});
      await due.check();
      assert.ok(await rows.count() >= 1);
      await due.uncheck();
      await btn('Filters').click();
      await page.getByRole('button',{name:/View all/}).click();
      assert.ok(await due.isChecked());
      await btn('Clear').click();
      await search.fill('Guest ' + width);
      await page.waitForFunction(()=>document.querySelectorAll('.deposit-v4-table-scroll tbody tr').length===1);
      assert.equal(await rows.count(),1);
      await rows.first().getByRole('button').click();
      await details.waitFor();
      await fit('detail');
      assert.ok(await btn('Release hold').isDisabled());
      await btn('Record review').click();
      await btn('Cancel').click();
      await btn('Record review').click();
      await btn('Confirm review').click();
      await btn('Reviewed').waitFor();
      await btn('Request guest action').click();
      await btn('Confirm email').click();
      await page.getByText(/Email accepted for delivery/).waitFor();
      await btn('Close selected deposit').click();
      await details.waitFor({state:'hidden'});
      await page.locator('.deposit-v4-expiring > div button').filter({hasText:'Guest stay'+width}).click();
      await details.waitFor();
      await fit('scheduled');
      const receipt = await download(link('Download'));
      assert.match(receipt,/126.00/);
      await link('Stay statement').click();
      await page.waitForURL('**/receipt/**');
      await page.goto(url);
      const selectStay = async () => {
        await search.fill('Guest stay'+width);
        await rows.first().click();
        await details.waitFor();
      };
      await selectStay();
      await link('View payment').click();
      await page.locator('.ops-pay-detail').waitFor();
      await btn('Back').click();
      await search.waitFor();
      await selectStay();
      await details.locator('a[href*="/ops/reservations/"]').click();
      await page.waitForURL('**/ops/reservations/**');
      await btn('Back').click();
      await search.waitFor();
      await selectStay();
      await btn('Release hold').click();
      await btn('Confirm release').click();
      await page.getByText(/Authorization released/).waitFor();
      await details.press('Escape');
      await details.waitFor({state:'hidden'});
      if (width === 1440) {
        await btn('Clear').click();
        for (const w of [1200,980,834,640,390,320,1440]) {
          await page.setViewportSize({width:w,height:800});
          await fit('resize'+w);
        }
      }
      assert.deepEqual(errors,[]);
      console.log('Deposits controls PASS',width);
      await context.close();
    }
  } finally { await browser.close(); }
})().catch(e=>{ console.error(e); process.exitCode=1; });
