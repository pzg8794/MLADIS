const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.QA_PLAYWRIGHT || 'playwright');

const origin = process.env.QA_ORIGIN;
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert(!['8000', '8001'].includes(new URL(origin).port), 'No mutations of serving environments');
const output = process.argv[2];

(async () => {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: process.env.QA_CHROME });
  const results = [];
  try {
    for (const width of [1440, 834, 390]) {
      const context = await browser.newContext({ viewport: { width, height: width === 390 ? 844 : 900 }, extraHTTPHeaders: { DNT: '1' } });
      await context.route('**/*', (route) => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
      const page = await context.newPage();
      page.setDefaultTimeout(10000);
      const errors = [];
      page.on('pageerror', (error) => errors.push(error.message));
      await page.goto(origin + '/ops/payments/');
      await page.locator('input[name="username"]').fill('guest-manager');
      await page.locator('input[name="password"]').fill('Synthetic-Guest-Only-749!');
      await page.getByRole('button', { name: 'Log in', exact: true }).click();
      const base = origin + '/ops/payments/';
      const fit = async label => {
        await page.screenshot({path: path.join(output, label + '-' + width + '.png')});
        const overflow = await page.evaluate(() => [...document.querySelectorAll(
          'html,.ops-pay-page,.ops-pay-layout,.ops-pay-main,.ops-pay-toolbar,.ops-pay-summary,.ops-pay-detail,.ops-pay-footer'
        )].filter(el => el.scrollWidth > el.clientWidth + 2).map(el => [el.className,el.clientWidth,el.scrollWidth]));
        assert.deepEqual(overflow, [], label + width + JSON.stringify(overflow));
      };
      const link = name => page.getByRole('link', {name, exact:true});
      const button = name => page.getByRole('button', {name, exact:true});
      await page.locator('.ops-pay-row').first().waitFor();
      await fit('ledger');
      const back = button('Back');
      assert.ok(await back.isVisible());
      assert.equal(await back.getAttribute('title'), 'Back to Command Center');
      await back.click();
      await page.waitForURL(origin + '/ops/dashboard/');
      await page.goto(base);
      assert.equal(await page.locator('.ops-pay-row').count(), 10);
      const box = page.locator('.ops-pay-table-shell');
      assert.ok(await box.evaluate(el => el.scrollHeight > el.clientHeight && el.clientHeight > 100));
      assert.ok(await page.locator('.ops-pay-footer').evaluate(el => el.getBoundingClientRect().bottom <= innerHeight + 1));
      await page.getByLabel('Select all transactions on this page').check();
      const download = async target => {
        const [file] = await Promise.all([page.waitForEvent('download'), target.click()]);
        return fs.readFileSync(await file.path(), 'utf8');
      };
      const csv = await download(button('Export selected (10)'));
      assert.equal(csv.split('\r\n').length, 11);
      assert.ok(csv.includes("'=Synthetic"));
      await box.evaluate(el => el.scrollTop = 84);
      const offset = await box.evaluate(el => el.scrollTop);
      assert.ok(offset > 0);
      await Promise.all([page.waitForNavigation(), link('2').click()]);
      await page.locator('.ops-pay-pagination a.is-active').filter({hasText:'2'}).waitFor();
      await button('Back').click();
      await page.locator('.ops-pay-pagination a.is-active').filter({hasText:'1'}).waitFor();
      await page.waitForFunction(top => document.querySelector('.ops-pay-table-shell')?.scrollTop === top, offset);
      await Promise.all([page.waitForNavigation(), link('2').click()]);
      assert.equal(await page.locator('.ops-pay-pagination a.is-active').innerText(), '2');
      const filters = page.locator('#payment-filter-toggle');
      if (await filters.isVisible()) await filters.click();
      await page.locator('[name=date_from]').fill('2020-01-01');
      await page.locator('[name=date_to]').fill('2039-12-31');
      await fit('range');
      await page.getByLabel('Rows per page').selectOption('25');
      await page.getByLabel('Transaction type').selectOption('stay_payment');
      await page.getByLabel('Filter by status').selectOption('Pending');
      await page.getByLabel('Filter by payment method').selectOption('Direct invoice');
      await Promise.all([page.waitForNavigation(), button('Apply').click()]);
      await page.waitForLoadState('load');
      assert.equal(await page.locator('.ops-pay-row').count(), 25);
      if (!await page.getByLabel('Filter by payment method').isVisible()) {
        await filters.click();
        await page.locator('#payment-filter-toggle[aria-expanded="true"]').waitFor();
      }
      await page.getByLabel('Filter by payment method').selectOption('Card on file');
      const key = 'QA-' + width;
      await page.locator('input[name="search"]').fill(key);
      await Promise.all([page.waitForNavigation(), button('Apply').click()]);
      await link(key).click();
      await page.locator('.ops-pay-detail').waitFor();
      await fit('detail');
      const destination = new URL(await link('View reservation').getAttribute('href'), origin);
      assert.ok(destination.searchParams.get('selected'));
      const detailUrl = page.url();
      await link('Damage deposit hold').click();
      await page.locator('tr.is-selected').waitFor();
      await page.locator('.deposit-v4-workspace--detail-open').waitFor();
      await button('Back').click();
      await page.waitForURL(detailUrl);
      await page.locator('.ops-pay-detail').waitFor();
      const invoice = await download(link('Download invoice'));
      assert.ok(invoice.includes(key) && !invoice.includes('<script'));
      await Promise.all([page.waitForNavigation(), link('Close detail').click()]);
      assert.equal(await page.getByLabel('Rows per page').inputValue(), '25');
      await link(key).click();
      for (const [action, note] of [['Send invoice','accepted for delivery'],['Mark as paid','No funds moved']]) {
        await page.locator('summary').filter({hasText:action}).click();
        await button('Confirm ' + action.toLowerCase()).click();
        await page.getByText(new RegExp(note)).waitFor();
      }
      await page.goto(base);
      await link('Airbnb Paid').click();
      await page.getByText(/23.00 USD/).waitFor();
      const statement = await download(link('Download'));
      assert.ok(statement.includes('6.00 USD') && !statement.includes('Private test name'));
      await fit('payouts');
      const unfiltered = page.url();
      await page.getByLabel('Search Airbnb payouts').fill('Synthetic');
      await page.locator('[name=date_from]').fill('2022-05-08');
      await page.locator('[name=date_to]').fill('2022-05-08');
      await button('Search').click();
      await page.locator('.payout-summary strong').filter({hasText:'8.00 USD'}).waitFor();
      assert.equal(await page.locator('.ops-pay-payouts tbody tr').count(), 1);
      const resultsUrl = page.url();
      await link('Calendar Analytics').click();
      await page.waitForURL('**/ops/calendar/analytics/**');
      await button('Back').press('Enter');
      await page.waitForURL(resultsUrl);
      assert.equal(await page.getByLabel('Search Airbnb payouts').inputValue(), 'Synthetic');
      assert.equal(await page.locator('[name=date_from]').inputValue(), '2022-05-08');
      await button('Back').click();
      await page.waitForURL(unfiltered);
      await page.waitForFunction(()=>document.querySelector('[name=date_from]')?.value !== '2022-05-08');
      await button('Back').click();
      await page.waitForURL(base);
      await link('Airbnb Paid').click();
      await Promise.all([page.waitForNavigation(), link('Clear').click()]);
      await Promise.all([page.waitForNavigation(), link('Direct').click()]);
      await Promise.all([page.waitForNavigation(), link('Load Airbnb guests').click()]);
      await page.locator('#guest-file').waitFor();
      await button('Back').click();
      await page.waitForURL(base);
      await link('Calendar Analytics').click();
      await page.waitForURL('**/ops/calendar/analytics/');
      await page.goto(base);
      await Promise.all([page.waitForNavigation(), link('Clear filters').click()]);
      if (width === 1440) {
        for (const resized of [1140, 900, 720, 500, 390, 834, 1440]) {
          await page.setViewportSize({width: resized, height: 850});
          await fit('resize-' + resized);
        }
      }
      await Promise.all([page.waitForNavigation(), link('Payout notices').click()]);
      const day = new Date();
      const date = day.getUTCDate() + ' de ' + day.toLocaleString('es', {month:'long',timeZone:'UTC'});
      const sample = [
        'Hoy tramitamos el pago de USD $6.00',
        'Tu dinero se envió el ' + date + ' y debería llegarte a más tardar el' + date + ' de ' + day.getUTCFullYear() + '.',
        'Private Bank', 'ID de cobro', 'M-Test000000', 'Private Name $6.00 USD',
        'Alojamiento • 1/4/2022 - 3/4/2022', 'Stay (123)', 'HM12345678', 'Total pagado: $6.00 USD'
      ].join('\r\n');
      let reads = 0;
      const headers = Object.entries({'From':'test@airbnb.com','Delivered-To':'owner@example.test',
        'Authentication-Results':'mx.google.com; dmarc=pass header.from=airbnb.com;', 'Message-ID':'test-notice',
        Subject:'Te enviamos un cobro'}).map(([name,value])=>({name,value}));
      await context.route('https://gmail.googleapis.com/**', async route => {
        const url = new URL(route.request().url());
        assert.equal(route.request().headers().authorization,'Bearer private-test-only');
        if (url.pathname.endsWith('/profile')) return route.fulfill({json:{emailAddress:'owner@example.test'}});
        if (url.pathname.endsWith('/messages')) {
          assert.match(url.searchParams.get('q'),/payout sent.* after:\d+/);
          return route.fulfill({json:{messages:[{id:'abc'}]}});
        }
        reads++;
        await route.fulfill({json:{id:'abc',internalDate:String(Date.now()),payload:{
          mimeType:'text/plain',headers,body:{data:Buffer.from(sample).toString('base64url')}}}});
      });
      const posts = [];
      page.on('request', req=>{
        if (req.method()==='POST' && req.url().startsWith(base)) posts.push(decodeURIComponent(req.postData().replaceAll('+',' ')));
      });
      await page.evaluate(()=>{ window.google={accounts:{oauth2:{initTokenClient:opts=>({
        requestAccessToken:()=>opts.callback({scope:opts.scope,access_token:'private-test-only'})
      })}}}; });
      await Promise.all([page.waitForNavigation(),button('Load from Gmail').click()]);
      await page.locator('.payout-line strong').filter({hasText:'6.00 USD'}).waitFor();
      assert.equal(await page.locator('.payout-line').count(),1);
      assert.ok(await page.locator('.payout-line').evaluate(line => {
        const boxes = [...line.children].map(cell=>cell.getBoundingClientRect());
        return boxes.every((a,i) => boxes.slice(i+1).every(b =>
          a.bottom<=b.top || b.bottom<=a.top || a.right<=b.left || b.right<=a.left));
      }));
      assert.equal(reads,width===1440?1:0);
      assert.equal(posts.length,2);
      assert.doesNotMatch(posts.join(' '),/Private Name|Private Bank|private-test-only|owner@example.test/);
      await fit('gmail-notices');
      await link('Airbnb Paid').click();
      await page.getByText(/23.00 USD/).waitFor();
      assert.deepEqual(errors, []);
      results.push(width);
      await context.close();
    }
    console.log('Payments browser checks passed:', results);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
