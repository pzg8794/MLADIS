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
      await page.goto(origin + '/ops/properties/');
      await page.locator('input[name="username"]').fill('guest-manager');
      await page.locator('input[name="password"]').fill('Synthetic-Guest-Only-749!');
      await page.getByRole('button', { name: 'Log in', exact: true }).click();
      const fit = async label => {
        const overflow = await page.evaluate(() => [...document.querySelectorAll('html,.ops-sl-page,.ops-sl-scroll,.ops-sl-detail,.ops-sl-card,.ops-sl-editor')]
          .filter(el => el.scrollWidth > el.clientWidth + 2).map(el => [el.className, el.scrollWidth, el.clientWidth]));
        assert.deepEqual(overflow, [], width + ' ' + label + ': ' + JSON.stringify(overflow));
      };
      const shot = label => page.screenshot({path: path.join(output, width + '-' + label + '.png')});
      const click = selector => page.locator(selector).first().click();
      const listing = page.locator('.ops-sl-card').filter({hasText: 'Sample G-101'}).first();
      const search = page.getByLabel('Search properties');
      const navigate = async label => page.getByRole('link', {name: label, exact:true}).first().click();
      await search.waitFor();
      await fit('directory');
      await Promise.all([page.waitForNavigation(), navigate('Next')]);
      await Promise.all([page.waitForNavigation(), navigate('Previous')]);
      for (const tab of ['Published','Draft','Featured','Combined','Maintenance','All']) {
        await Promise.all([page.waitForNavigation(), click('.ops-sl-tab:text-is("' + tab + '")')]);
        assert.match(await page.locator('.ops-sl-tab--active').innerText(), new RegExp(tab,'i'));
      }
      await search.fill('Test district');
      await Promise.all([page.waitForNavigation(), click('.ops-sl-filters button')]);
      assert.equal(await page.locator('.ops-sl-card').count(), 3);
      await fit('results');
      await shot('directory');
      for (const box of await page.locator('[name=compare]').all()) await box.check();
      await Promise.all([page.waitForNavigation(), click('.ops-sl-list__footer button')]);
      assert.equal(await page.locator('.ops-sl-comparison strong').count(), 3);
      await fit('compare');
      await Promise.all([page.waitForNavigation(), navigate('Close comparison')]);
      await Promise.all([page.waitForNavigation(), listing.click()]);
      await fit('detail');
      const loaded = () => page.waitForFunction(() =>
        [...document.querySelectorAll('.ops-sl-detail img, .ops-sl-card img')].filter(img => img.offsetWidth)
          .every(img => img.complete && img.naturalWidth > 0));
      await loaded();
      await shot('detail');
      const photoStart = await page.evaluate(()=>performance.timeOrigin);
      await Promise.all([page.waitForNavigation(), navigate('Photo 2')]);
      assert.equal(await page.evaluate(()=>performance.timeOrigin), photoStart);
      assert.match(await page.locator('.ops-sl-detail__photo-wrap img').getAttribute('src'), /3br.jpg$/);
      await loaded();
      await Promise.all([page.waitForNavigation(), navigate('Photo 1')]);
      const follow = async selector => {
        const url = await page.locator(selector).first().getAttribute('href');
        assert.ok(url.startsWith('/'));
        const result = await context.request.get(origin + url, {maxRedirects:0});
        assert.equal(result.status(), 200, url);
      };
      for (const link of ['Preview public page', 'Open calendar', 'Advanced settings']) {
        await follow('.ops-sl-detail__actions a:has-text("' + link + '")');
      }
      await follow('.v4-new-button');
      assert.match(await page.locator('.ops-sl-detail__actions a[target]').getAttribute('href'), /^https:\/\/www.airbnb.com\/rooms\/582161420407543691/);
      await Promise.all([page.waitForNavigation(), navigate('View reservations →')]);
      assert.match(await page.locator('.ops-sl-linked').first().getAttribute('href'), /selected=direct-/);
      await follow('.ops-sl-linked');
      await Promise.all([page.waitForNavigation(), navigate('Close reservations')]);
      await click('summary:has-text("View maintenance")');
      assert.ok(await page.getByText('Check light',{exact:false}).first().isVisible());
      await follow('details a:has-text("New work order")');
      await follow('details a:text-is("Edit")');
      await click('summary:has-text("Sample rule")');
      await Promise.all([page.waitForNavigation(), navigate('Edit tagline →')]);
      await page.waitForURL(/editor=edit#id_short_description/);
      await Promise.all([page.waitForNavigation(), navigate('Cancel')]);
      await page.locator('.ops-sl-detail__name').first().waitFor();
      await Promise.all([page.waitForNavigation(), navigate('Edit property')]);
      await page.waitForURL(/editor=edit$/);
      await fit('edit');
      await page.locator('#id_short_description').fill('Updated ' + width);
      await Promise.all([page.waitForEvent('framenavigated', frame => frame === page.mainFrame()),
                         click('.ops-sl-editor button[type=submit]')]);
      await page.getByText('Property saved.',{exact:true}).first().waitFor();
      await page.locator('.ops-sl-tagline').filter({hasText: 'Updated ' + width}).waitFor({state:'attached'});
      assert.ok(await page.getByText('Updated ' + width).count());
      await Promise.all([page.waitForNavigation(), navigate('Close detail panel')]);
      await Promise.all([page.waitForNavigation(), navigate('+ Add New Property')]);
      await fit('create');
      await page.locator('#id_name').fill('Created ' + width);
      await page.locator('#id_slug').fill('test-created-' + width);
      await page.locator('#id_short_description').fill('Created in test');
      await click('.ops-sl-editor button[type=submit]');
      await page.locator('.ops-sl-detail__name').filter({hasText:'Created ' + width}).waitFor();
      await Promise.all([page.waitForNavigation(), navigate('Close detail panel')]);
      await search.fill('no matches');
      await Promise.all([page.waitForNavigation(), click('.ops-sl-filters button')]);
      await page.locator('.ops-sl-empty').waitFor();
      await Promise.all([page.waitForNavigation(), navigate('Clear')]);
      for (const w of [390,834,1440]) {
        await page.setViewportSize({width:w, height:800});
        await page.waitForFunction(target => innerWidth === target, w);
        await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
        await fit('resize ' + w);
      }
      assert.deepEqual(errors, []);
      results.push({width, navigation:true, edit:true, addDraft:true, comparison:true, resize:true});
      await context.close();
    }
    console.log(JSON.stringify(results));
  } finally {
    await browser.close();
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
