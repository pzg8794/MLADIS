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
    for (const [i,width] of [1440, 834, 390].entries()) {
      const context = await browser.newContext({ viewport:{width,height:width === 390 ? 844 : 900}, reducedMotion:'reduce' });
      await context.route('**/*', r => new URL(r.request().url()).origin === origin ? r.continue() : r.abort());
      const page = await context.newPage();
      page.setDefaultTimeout(7000);
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      const btn = name => page.getByRole('button',{name,exact:true});
      const link = name => page.locator('.ops-rpt').getByRole('link',{name,exact:true});
      const fit = async label => {
        await page.screenshot({path:output + '/reports-' + label + '-' + width + '.png'});
        const clipped = await page.evaluate(() => [...document.querySelectorAll(
          'html,.ops-rpt,.ops-chart-card,.ops-kpi,.ops-stays-scroll,.report-actions,.ops-hm-cell,.report-money,.ops-dl'
        )].filter(x => x.scrollWidth > x.clientWidth + 2).map(x => [x.className,x.scrollWidth,x.clientWidth]));
        assert.deepEqual(clipped, [], label + width + JSON.stringify(clipped));
      };
      const download = async target => {
        const [file] = await Promise.all([page.waitForEvent('download'),target.click()]);
        return fs.readFileSync(await file.path(),'utf8');
      };
      await page.goto(origin + '/ops/reports/');
      await page.locator('[name=username]').fill('guest-manager');
      await page.locator('[name=password]').fill('Synthetic-Guest-Only-749!');
      const endpoint = origin + '/api/ops/reports/';
      await page.route(endpoint, route => route.abort());
      await btn('Log in').click();
      await btn('Retry').waitFor();
      await page.unroute(endpoint);
      await btn('Retry').click();
      const visible = () => btn('CSV').waitFor();
      await visible();
      const metric = i => page.locator('.ops-kpi__value').nth(i).innerText();
      assert.equal(await metric(0),'5');
      assert.equal(await metric(1),'8');
      assert.equal(await metric(2),'3');
      assert.equal(await page.locator('.ops-stays tbody tr').count(),3);
      assert.equal(await link('Calendar').getAttribute('href'), '/ops/calendar/');
      await fit('start');
      for (const days of [7,30,90,365]) {
        await btn(days+' days').click();
        await visible();
        assert.equal(await page.locator('.ops-rev-svg circle').count(), days);
      }
      await btn('Refresh report').click();
      await visible();
      for (const index of ['1','2','0']) {
        await page.getByLabel('Trend metric').selectOption(index);
        await page.getByLabel('Trend interval').selectOption('7');
        assert.equal(await page.locator('.ops-rev-svg circle').count(),53);
        await page.getByLabel('Trend interval').selectOption('1');
      }
      await page.locator('.report-trend-data summary').click();
      await page.getByLabel('Calendar month').selectOption({index:0});
      const cell = page.locator('button.ops-hm-cell').first();
      await cell.click();
      assert.equal(await cell.getAttribute('aria-pressed'),'true');
      await page.locator('.ops-bottom-row').scrollIntoViewIfNeeded();
      await fit('stays');
      await page.locator('.report-breakdowns summary').click();
      await fit('breakdowns');
      const from = page.locator('.ops-rpt input[type=date]').first();
      const to = page.locator('.ops-rpt input[type=date]').last();
      const today = await to.inputValue();
      await from.fill('2040-01-01');
      await btn('Apply').click();
      await page.locator('.ops-rpt [role=alert]').waitFor();
      await from.fill(today);
      await btn('Apply').click();
      await visible();
      assert.equal(await metric(0),'1');
      assert.equal(await metric(1),'1');
      assert.equal(await page.locator('button.ops-hm-cell').count(),1);
      const json = JSON.parse(await download(btn('JSON')));
      assert.equal(json.report_since, today);
      assert.equal(json.report_until, today);
      assert.ok(!JSON.stringify(json).includes('private-address'));
      assert.ok(!JSON.stringify(json).includes('Airbnb host payouts'));
      const csv = await download(btn('CSV'));
      assert.ok(csv.includes('"Stay arrivals","1"') && csv.includes(today) && !csv.includes('private-address'));
      await page.setViewportSize({width:320,height:780});
      await fit('narrow');
      for (const x of [540,720,1000,1199,1280,1440,width]) {
        await page.setViewportSize({width:x,height:850});
        await fit('resize'+x);
      }
      await link('Calendar').click();
      await page.waitForURL(origin + '/ops/calendar/');
      await page.goBack();
      await visible();
      await link('Load Airbnb guests').click();
      await page.getByRole('heading',{name:'Load Airbnb guests'}).waitFor();
      await page.locator('#guest-records').fill('[]');
      await btn('Preview matches').click();
      await page.locator('.ops-cx-editor [role=alert]').waitFor();
      const date = offset => {
        const value = new Date(today + 'T12:00:00Z');
        value.setUTCDate(value.getUTCDate() - offset - i);
        return value.toISOString().slice(0,10);
      };
      await page.locator('#guest-records').fill(JSON.stringify([{listing_id:'123',confirmation_code:'HM0000000'+i,
        guest_name:'Synthetic Guest',check_in:date(5),check_out:date(4)}]));
      await btn('Preview matches').click();
      await btn('Load 1 matched records').click();
      await page.waitForURL(origin + '/ops/guests/?source=airbnb');
      await page.goto(origin+'/ops/reports/');
      await visible();
      assert.ok((await page.locator('.report-money').innerText()).includes((i+1)+' of 3'));
      assert.deepEqual(errors,[]);
      await context.close();
      console.log('Reports controls OK', width);
    }
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
