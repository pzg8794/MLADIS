const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.QA_PLAYWRIGHT || 'playwright');

const origin = process.env.QA_ORIGIN || 'http://127.0.0.1:8002';
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
const output = process.argv[2];
const label = process.env.QA_LABEL || 'sandbox';
const observations = [];

(async () => {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.QA_CHROME, headless: true });
  try {
    for (const width of [1440, 834, 390]) {
      const context = await browser.newContext({ viewport: { width, height: 1000 }, extraHTTPHeaders: { DNT: '1', 'Sec-GPC': '1' }, reducedMotion: 'no-preference' });
      await context.addCookies([{ name: 'mladis_analytics_consent', value: 'denied', url: origin }]);
      await context.route('**/*', route => {
        const request = route.request();
        const url = new URL(request.url());
        // The map's own read-only data RPCs need POST; application mutations
        // and every other provider remain blocked in this visual smoke.
        if (!['GET', 'HEAD'].includes(request.method())) {
          return request.method() === 'POST' && url.hostname === 'maps.googleapis.com'
            && /^\/\$rpc\/google\.internal\.maps\.mapsjs\.v1\.MapsJsInternalService\/(Get|Init)/.test(url.pathname)
            ? route.continue() : route.abort();
        }
        if (url.origin === origin || ['image', 'font'].includes(request.resourceType()) || /(^|\.)(google\.com|googleapis\.com|gstatic\.com)$/.test(url.hostname)) return route.continue();
        return route.abort();
      });
      const page = await context.newPage();
      const errors = [];
      const mapResponses = [];
      page.on('pageerror', error => errors.push(error.message));
      page.on('response', response => { if (response.url().startsWith('https://www.google.com/maps/embed')) mapResponses.push(response.status()); });
      const apiResponse = page.waitForResponse(response => response.url().startsWith(origin + '/api/site/summary/'));
      await page.goto(origin, { waitUntil: 'domcontentloaded' });
      const data = await (await apiResponse).json();
      await page.locator('.public-home-loved-card').waitFor();
      await page.waitForTimeout(1500);
      const featured = data.stays.find(stay => stay.id === data.homepage_featured_stay_id);
      const hero = page.locator('.public-hero__stay');
      assert.equal(await hero.locator('.public-home-v5-hero-card__title-link').getAttribute('href'), featured.detail_url);
      assert.equal(await hero.locator('.public-home-v5-rating-badge').innerText(), featured.rating);
      assert.equal(await hero.locator('.public-home-v5-stars svg').count(), 5);
      assert((await hero.locator('.public-home-v5-hero-card__split').innerText()).includes(data.deposit_policy_label));
      const metrics = page.locator('.public-home-metrics--strip > .public-home-metric');
      assert.equal(await metrics.count(), 4);
      assert((await metrics.nth(1).innerText()).includes(featured.rating));
      assert((await metrics.nth(2).innerText()).includes(data.deposit_policy_label));
      const cards = page.locator('#stays .public-stay-card');
      assert.equal(await cards.count(), data.stays.length);
      assert.equal(await page.locator('[data-stay-card="hero"]').count(), 1);
      assert.equal(await page.locator('[data-stay-card="listing"]').count(), data.stays.length);
      assert.equal(await page.locator('[data-stay-card="map"]').count(), data.stays.length);
      for (const card of await page.locator('[data-stay-card]').all()) {
        const id = Number(await card.getAttribute('data-stay-id'));
        const property = data.stays.find(stay => stay.id === id);
        assert(property, `Unknown card property ${id}`);
        const rating = card.locator('.public-guest-rating--badge').first();
        assert(await rating.isVisible(), `Missing rating in ${await card.getAttribute('data-stay-card')} card ${id}`);
        assert.equal(await rating.innerText(), property.rating);
        assert((await rating.getAttribute('aria-label')).includes(String(property.review_count)));
      }
      assert.equal(await page.locator('#stays .public-home-v5-map-card').count(), 0);
      if (width === 1440) {
        const boxes = await cards.evaluateAll(elements => elements.map(element => { const b = element.getBoundingClientRect(); return { x: b.x, y: b.y, width: b.width }; }));
        assert(Math.max(...boxes.map(box => box.y)) - Math.min(...boxes.map(box => box.y)) < 2);
        assert(Math.max(...boxes.map(box => box.width)) - Math.min(...boxes.map(box => box.width)) < 2);
      }
      assert.equal(await page.locator('.public-home-v5-rules-map .public-home-v5-stay-marker').count(), data.stays.length);
      await page.locator('.public-restored-rules-details summary').click();
      assert.equal(await page.locator('.public-restored-rules-details .public-stay-rules-list li').count(), featured.rules.length);
      await page.locator('.public-restored-rules-details summary').click();
      assert.equal(await page.locator('.public-home-v5-trust-strip article').count(), 3);
      assert.equal(await page.locator('.public-home-v5-area__cards article').count(), 4);
      const areaMap = page.locator('.public-home-v5-map-card--area iframe');
      const initialMap = await areaMap.getAttribute('src');
      await page.getByRole('button', { name: 'Zoom in', exact: true }).click();
      assert.notEqual(await areaMap.getAttribute('src'), initialMap);
      await page.getByRole('button', { name: 'Zoom out', exact: true }).click();
      assert.equal(await areaMap.getAttribute('src'), initialMap);
      assert.equal(await page.locator('#booking .public-booking__form-stack > .public-guest-spotlight').count(), 1);
      assert(await page.locator('#booking').getByText('No payment or deposit is collected when you send an inquiry.', { exact: true }).isVisible());
      assert(await page.locator('#booking .public-agent-action').count());
      await page.mouse.move(0, 0);
      for (const [name, selector] of [['stays', '#stays'], ['trust', '#rules'], ['booking', '#booking'], ['area', '#area']]) {
        await page.locator(selector).scrollIntoViewIfNeeded();
        await page.waitForTimeout(700);
        await page.locator(selector).screenshot({ path: path.join(output, `${label}-${width}-${name}.png`), animations: 'disabled' });
      }
      await page.evaluate(() => scrollTo(0, 0));
      await page.screenshot({ path: path.join(output, `${label}-${width}-header.png`), animations: 'disabled' });
      await page.screenshot({ path: path.join(output, `${label}-${width}-full.jpg`), type: 'jpeg', quality: 85, fullPage: true, animations: 'disabled' });
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 2));
      const broken = await page.evaluate(() => [...document.images].filter(image => image.complete && !image.naturalWidth).map(image => image.src));
      assert.deepEqual(broken, []);
      assert.deepEqual(errors, []);
      let trustRotation;
      if (width === 1440) {
        const now = Date.now();
        await page.clock.install({ time: now });
        await page.clock.pauseAt(now + 1000);
        await page.reload({ waitUntil: 'domcontentloaded' });
        await page.locator('.public-home-v5-trust-card').waitFor();
        await page.mouse.move(0, 0);
        const active = async () => page.locator('.public-home-v5-trust-card__pager button.is-active').innerText();
        trustRotation = [await active()];
        for (let i = 0; i < 3; i++) { await page.clock.runFor(15000); trustRotation.push(await active()); }
        assert.deepEqual(trustRotation, ['2', '3', '1', '2']);
        await page.getByRole('button', { name: 'Trust page 1', exact: true }).click();
        assert.equal(await active(), '1');
        await page.clock.runFor(30000);
        assert.equal(await active(), '1');
        await page.getByRole('button', { name: 'Next trust page', exact: true }).click();
        assert.equal(await active(), '2');
        await page.getByRole('button', { name: 'Previous trust page', exact: true }).click();
        assert.equal(await active(), '1');
      }
      await page.goto(origin + '/about/', { waitUntil: 'domcontentloaded' });
      await page.locator('[data-stay-card="listing"]').first().waitFor();
      const aboutCards = page.locator('[data-stay-card="listing"]');
      assert.equal(await aboutCards.count(), data.stays.length);
      for (const card of await aboutCards.all()) {
        const propertyId = Number(await card.getAttribute('data-stay-id'));
        const property = data.stays.find(stay => stay.id === propertyId);
        assert.equal(await card.locator('.public-guest-rating--badge').innerText(), property.rating);
      }
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 2));
      await page.screenshot({ path: path.join(output, `${label}-${width}-about.png`), fullPage: true, animations: 'disabled' });
      observations.push({ label, origin, width, capturedAt: new Date().toISOString(), featuredId: featured.id, cards: data.stays.length, aboutCards: data.stays.length, rules: featured.rules.length, depositPolicy: data.deposit_policy_label, mapResponses, errors, broken, trustRotation, transactions: 'NOT EXECUTED - application GET/HEAD only; official Maps read-only RPCs permitted' });
      fs.writeFileSync(path.join(output, `${label}-layout-observations.json`), JSON.stringify(observations, null, 2));
      console.log(`PASS ${label} ${width}px`);
      await context.close();
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
