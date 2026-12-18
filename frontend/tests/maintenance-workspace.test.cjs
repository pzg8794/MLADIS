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
      const context = await browser.newContext({ viewport: { width, height: 1000 }, extraHTTPHeaders: { DNT: '1' } });
      await context.route('**/*', (route) => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
      const page = await context.newPage();
      page.setDefaultTimeout(10000);
      const errors = [];
      page.on('pageerror', (error) => errors.push(error.message));
      await page.goto(origin + '/ops/maintenance/');
      await page.locator('input[name="username"]').fill('guest-manager');
      await page.locator('input[name="password"]').fill('Synthetic-Guest-Only-749!');
      await page.getByRole('button', { name: 'Log in', exact: true }).click();
      const click = selector => page.locator(selector).first().click();
      const snap = async stage => {
        await page.screenshot({path:path.join(output, stage+'-'+width+'.png')});
        const overflow = await page.evaluate(() => [...document.querySelectorAll('html, .ops-mnt-page, .ops-mnt-editor, .ops-mnt-detail-card, .ops-mnt-table-shell, .ops-mnt-report, .ops-mnt-document, .ops-mnt-summary')]
          .filter(el=>el.scrollWidth>el.clientWidth+2).map(el=>[el.className,el.scrollWidth,el.clientWidth]));
        assert.deepEqual(overflow, [], width+' '+stage+': '+JSON.stringify(overflow));
      };
      await page.locator('#work-orders').waitFor();
      await snap('ledger');
      await click('a:has-text("Website work orders")');
      await page.locator('.ops-mnt-job-list').waitFor();
      assert.equal(await page.locator('.ops-mnt-job-list article').count(), 12);
      assert.ok(await page.locator('.ops-mnt-job-list').evaluate(el => el.scrollHeight > el.clientHeight && el.scrollWidth <= el.clientWidth));
      assert.ok(await page.locator('.ops-mnt-job-filters').evaluate(form =>
        form.querySelector('a').getBoundingClientRect().left - form.querySelector('button').getBoundingClientRect().right >= 6));
      await snap('website');
      await click('.ops-mnt-pagination a:has-text("2")');
      await page.waitForURL(/page=2/);
      assert.equal(await page.locator('.ops-mnt-job-list article').count(), 12);
      await page.fill('input[name=q]', 'ffb00ef');
      await page.selectOption('select[name=area]', 'ops.calendar.workspace');
      await click('button:has-text("Apply")');
      await page.waitForURL(/area=ops.calendar.workspace/);
      assert.equal(await page.locator('.ops-mnt-job-list article').count(), 1);
      await click('.ops-mnt-job-list summary');
      assert.ok(await page.locator('a[href*="commit/ffb00ef"]').isVisible());
      assert.equal(await page.getByRole('list', { name: 'Jobs for Calendar' }).locator('li').count(), 3);
      assert.ok(await page.locator('.ops-mnt-job-list').evaluate(el => el.scrollWidth <= el.clientWidth));
      await snap('jobs');
      await click('a:has-text("Reset")');
      await click('a:has-text("Property work orders")');
      await page.locator('#work-orders').waitFor();
      await click('.ops-mnt-pagination a:has-text("2")');
      await page.waitForURL(/page=2/);
      await click('a:has-text("View all work orders")');
      await click('.ops-mnt-tabs a:has-text("Pending")');
      await page.waitForURL(/tab=pending/);
      await click('a:has-text("New Work Order")');
      await page.fill('#id_title','Repair '+width);
      await page.selectOption('#id_item',{label:'Synthetic workshop'});
      await page.selectOption('#id_booking',await page.locator('#id_booking option:enabled').nth(1).getAttribute('value'));
      await page.selectOption('#id_priority','High');
      await page.selectOption('#id_work_type','repair');
      await page.fill('#id_cost_amount','25.75');
      await page.fill('#id_vendor_name','Example vendor');
      await snap('editor');
      await click('#editor footer button');
      await page.locator('#order-detail').waitFor();
      await click('.ops-mnt-photos .ops-mnt-btn');
      await page.selectOption('#id_status','completed');
      await page.fill('#id_description','Checked and repaired');
      await page.setInputFiles('#id_photos',{name:'fixture.png',mimeType:'image/png',buffer:Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=','base64')});
      await page.locator('#preview img').waitFor();
      await click('#editor footer button');
      await page.locator('.ops-mnt-photos img').waitFor();
      await page.locator('#order-detail').scrollIntoViewIfNeeded();
      assert(await page.locator('.ops-mnt-photos img').evaluate(img=>img.naturalWidth>0));
      await snap('details');
      for (const target of [390, 834, 1440, 1600, width]) {
        await page.setViewportSize({width:target,height:900});
        await page.waitForFunction(w=>innerWidth===w, target);
        await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
        const layout = await page.evaluate(()=>[...document.querySelectorAll('html,.ops-mnt-page,.ops-mnt-detail-card,.ops-mnt-table-shell')]
          .filter(el=>el.scrollWidth>el.clientWidth+2).map(el=>[el.className,el.scrollWidth,el.clientWidth]));
        assert.deepEqual(layout,[], 'Resized to '+target+': '+JSON.stringify(layout));
      }
      for (const link of await page.locator('.ops-mnt-links a').all()) {
        const dest = await link.getAttribute('href');
        assert.match(dest, /stay=calendar-qa-workshop|selected=direct-/);
        const response = await context.request.get(origin+dest, {maxRedirects:0});
        assert.equal(response.status(),200);
      }
      await click('a:has-text("Generate Report")');
      await page.locator('#print').waitFor();
      await snap('report');
      await page.evaluate(()=>{window.print=()=>document.body.dataset.printed='yes';});
      await click('#print');
      assert.equal(await page.getAttribute('body','data-printed'),'yes');
      await click('a:has-text("Back to order")');
      const [payload] = await Promise.all([page.waitForEvent('download'),click('a:has-text("Agent JSON")')]);
      assert.equal(JSON.parse(fs.readFileSync(await payload.path())).title,'Repair '+width);
      await click('a[aria-label="Close selected work order"]');
      await click('#toggle');
      await page.fill('#filters input[name=q]','Repair '+width);
      await click('#filters button');
      await page.locator('tr[data-work-order-url]').waitFor();
      assert.equal(await page.locator('tr[data-work-order-url]').count(),1);
      await click('#select-all');
      const [file] = await Promise.all([page.waitForEvent('download'),click('button[form=export]')]);
      assert(fs.readFileSync(await file.path(),'utf8').includes('Repair '+width));
      await click('a:has-text("Reset")');
      await click('.ops-mnt-row-open:has-text("Repair '+width+'")');
      await click('.ops-mnt-detail-actions a:has-text("Edit")');
      assert.equal(await page.inputValue('#id_status'),'completed');
      await click('a:has-text("Cancel")');
      await click('.ops-mnt-detail-actions a:has-text("Auto-generate")');
      page.once('dialog',dialog=>dialog.dismiss());
      await click('#suggest');
      assert.equal(await page.inputValue('#id_description'),'Checked and repaired');
      await click('#editor footer a');
      assert.deepEqual(errors,[]);
      results.push({width,errors,order:'completed',report:true,export:true});
      await context.close();
    }
    fs.writeFileSync(path.join(output,'results.json'),JSON.stringify(results));
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
