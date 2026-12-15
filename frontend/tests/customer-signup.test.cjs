const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.QA_PLAYWRIGHT || 'playwright');

const origin = process.env.QA_ORIGIN;
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert(!['8000', '8001'].includes(new URL(origin).port), 'Never mutate a serving environment');
const output = process.argv[2];
const password = 'Z9!qR7-V2mL8-tK5p';

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.QA_CHROME });
  const results = [];
  try {
    for (const width of [1440, 834, 390]) {
      const context = await browser.newContext({ viewport: { width, height: 1000 }, deviceScaleFactor: 1 });
      await context.route('**/*', route => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
      const page = await context.newPage();
      page.setDefaultTimeout(15000);
      const errors = [];
      try {
      page.on('pageerror', error => errors.push(error.message));
      page.on('response', response => {
        if (response.url() === origin + '/api/account/summary/') {
          response.json().then(body => console.log(JSON.stringify({ width, accountResponse: response.status(),
            authenticated: body.authenticated, verified: body.profile?.email_verified }))).catch(() => {});
        }
      });
      await page.goto(origin + '/accounts/signup/');
      await page.locator('#id_username').fill(`synthetic-customer-${width}`);
      await page.locator('#id_email').fill(`synthetic-customer-${width}@example.test`);
      await page.locator('#id_password1').fill(password);
      await page.locator('#id_password2').fill(password);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
      await page.screenshot({ path: path.join(output, `signup-${width}.jpg`), fullPage: true });
      await page.getByRole('button', { name: 'Create account', exact: true }).click();
      await page.getByRole('link', { name: 'Verify email', exact: true }).waitFor();
      let account = await (await context.request.get(origin + '/api/account/summary/')).json();
      assert.equal(account.authenticated, true);
      assert.equal(account.profile.email_verified, false);
      await page.screenshot({ path: path.join(output, `account-unverified-${width}.jpg`), fullPage: true });

      const messages = fs.readdirSync(path.join(output, 'emails')).map(name => fs.readFileSync(path.join(output, 'emails', name), 'utf8'));
      const message = messages.find(body => body.includes(`To: synthetic-customer-${width}@example.test`));
      assert(message, 'Actual application-generated confirmation email must exist');
      const confirmation = message.match(/http:\/\/127\.0\.0\.1:\d+\/oauth\/confirm-email\/[^\s<>]+\//)?.[0];
      assert(confirmation, 'Confirmation must use the isolated origin');
      await page.goto(confirmation);
      await page.getByRole('button', { name: 'Confirm', exact: true }).click();
      account = await (await context.request.get(origin + '/api/account/summary/')).json();
      assert.equal(account.profile.email_verified, true);
      await page.goto(origin + '/accounts/');
      await page.locator('.account-v2-page').waitFor();
      assert.equal(await page.getByRole('link', { name: 'Verify email', exact: true }).count(), 0);
      const logout = page.locator('form[action="/accounts/logout/"] button');
      console.log(JSON.stringify({ width, phase: 'after-confirmation', path: new URL(page.url()).pathname,
        nav: await page.locator('.public-nav').innerText() }));
      await logout.waitFor({ state: 'attached' });
      if (!(await logout.isVisible())) await page.getByRole('button', { name: 'Expand menu', exact: true }).click();
      await logout.click();
      await page.goto(origin + '/accounts/login/?next=/accounts/');
      await page.locator('input[name="username"]').fill(`synthetic-customer-${width}`);
      await page.locator('input[name="password"]').fill(password);
      await page.getByRole('button', { name: 'Log in', exact: true }).click();
      await page.waitForURL(origin + '/accounts/');
      await page.locator('.account-v2-page').waitFor();
      account = await (await context.request.get(origin + '/api/account/summary/')).json();
      assert.equal(account.authenticated, true);
      assert.equal(account.profile.email_verified, true);
      assert.equal(account.profile.is_staff, false);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
      await page.screenshot({ path: path.join(output, `account-verified-${width}.jpg`), fullPage: true });
      assert.deepEqual(errors, []);
      results.push({ width, signup: 'PASS', applicationEmail: 'PASS', confirmation: 'PASS',
        logoutAndSignin: 'PASS', redirect: 'PASS', leastPrivilege: 'PASS', responsive: 'PASS', consoleErrors: errors });
      await context.close();
      } catch (error) {
        await page.screenshot({ path: path.join(output, `failure-${width}.jpg`), fullPage: true });
        fs.writeFileSync(path.join(output, `failure-${width}.json`), JSON.stringify({
          path: new URL(page.url()).pathname, body: await page.locator('body').innerText(), errors,
        }, null, 2));
        throw error;
      }
    }
    fs.writeFileSync(path.join(output, 'customer-signup-results.json'), JSON.stringify(results, null, 2));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
