const assert = require('node:assert/strict');
const { chromium } = require(process.env.QA_PLAYWRIGHT || 'playwright');

const origin = process.env.QA_ORIGIN;
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert(!['8000', '8001'].includes(new URL(origin).port), 'No mutations of serving environments');


(async () => {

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
      await page.waitForURL(origin + '/ops/payments/');
      for (const [route, button, status] of [
        ['/ops/payments/?source=notices', '#payout-load', '#payout-state'],
        [process.env.QA_GUEST, '#guest-gmail', '#guest-gmail-status']
      ]) {
        await page.goto(origin + route);
        await page.locator(status).filter({hasText: /Gmail (checked|·)/}).waitFor();
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 2));
        const done = page.waitForResponse(r => r.request().postData()?.includes('action=pipeline'));
        await page.locator(button).click();
        assert.equal((await done).status(), 200);
      }
      await page.getByText('No matching confirmations.').waitFor();
      assert.deepEqual(errors, []);
      results.push(width);
      await context.close();
    }
    console.log('Gmail auto and manual', results);
  } finally { await browser.close(); }
})().catch(err => {console.error(err); process.exitCode = 1;});
