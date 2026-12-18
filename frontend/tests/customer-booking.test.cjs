const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.QA_PLAYWRIGHT || 'playwright');

const origin = process.env.QA_ORIGIN;
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert(!['8000', '8001'].includes(new URL(origin).port), 'Never mutate a serving environment');
const output = process.argv[2];
const password = 'Z9!qR7-V2mL8-tK5p';

async function login(page, username, destination) {
  await page.goto(origin + '/accounts/login/?next=' + encodeURIComponent(destination));
  await page.locator('input[name="username"]').fill(username);
  await page.locator('input[name="password"]').fill(password);
  await page.getByRole('button', { name: 'Log in', exact: true }).click();
  await page.waitForURL(origin + destination);
}

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.QA_CHROME });
  const results = [];
  try {
    for (const width of [1440, 834, 390]) {
      const guestContext = await browser.newContext({ viewport: { width, height: 1000 }, deviceScaleFactor: 1, extraHTTPHeaders: { DNT: '1' } });
      const staffContext = await browser.newContext({ viewport: { width, height: 1000 }, deviceScaleFactor: 1, extraHTTPHeaders: { DNT: '1' } });
      for (const context of [guestContext, staffContext]) {
        await context.route('**/*', route => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
      }
      const guest = await guestContext.newPage();
      const staff = await staffContext.newPage();
      const errors = [];
      for (const page of [guest, staff]) {
        page.setDefaultTimeout(15000);
        page.on('pageerror', error => errors.push(error.message));
      }
      try {
        const stayPath = '/stays/mladis-santo-domingo-guest-home/';
        await guest.goto(origin + stayPath);
        const signIn = guest.locator('.public-agent-action').first();
        const target = new URL(await signIn.getAttribute('href'), origin);
        assert.equal(target.origin, origin);
        assert.equal(target.searchParams.get('next'), stayPath + '#booking');
        await guest.goto(target.href);
        await guest.locator('input[name="username"]').fill(`journey-guest-${width}`);
        await guest.locator('input[name="password"]').fill(password);
        await guest.getByRole('button', { name: 'Log in', exact: true }).click();
        await guest.waitForURL(origin + stayPath + '#booking');
        await guest.locator('.public-agent-prompt textarea').first().waitFor();
        const form = guest.locator('form.public-booking-form');
        await form.waitFor();
        assert((await form.innerText()).toLowerCase().includes('no payment'));
        await form.locator('[name="guest_name"]').fill(`Synthetic Journey ${width}`);
        await form.locator('[name="email"]').fill(`journey-${width}@example.test`);
        await form.locator('[name="check_in"]').fill('2038-03-02');
        await form.locator('[name="check_out"]').fill('2038-03-04');
        await form.locator('[name="guests"]').fill('2');
        await form.locator('[name="message"]').fill('Synthetic test request only. No real stay.');
        await guest.getByRole('button', { name: 'Necessary only', exact: true }).click().catch(() => {});
        await form.screenshot({ path: path.join(output, `inquiry-${width}.jpg`) });
        const submitted = guest.waitForResponse(response => response.url() === origin + '/inquiries/' && response.request().method() === 'POST');
        await form.getByRole('button', { name: 'Send request', exact: true }).click();
        assert.equal((await submitted).status(), 201);
        await guest.getByRole('heading', { name: 'Request received', exact: true }).waitFor();
        await guest.locator('.public-booking__form-stack').screenshot({ path: path.join(output, `inquiry-received-${width}.jpg`) });

        await login(staff, 'journey-manager', '/ops/reservations/');
        await staff.getByRole('textbox', { name: 'Search reservations' }).fill(`Synthetic Journey ${width}`);
        await staff.getByText(`Synthetic Journey ${width}`, { exact: true }).first().click();
        await staff.getByRole('link', { name: 'Send reviewed quote', exact: true }).click();
        await staff.locator('#id_stay_amount').fill('178.25');
        await staff.locator('#id_note').fill('Synthetic reviewed stay total, required stay fees included.');
        assert.equal(await staff.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
        await staff.screenshot({ path: path.join(output, `staff-quote-${width}.jpg`), fullPage: true });
        await staff.getByRole('button', { name: 'Send reviewed quote', exact: true }).click();
        await staff.getByRole('status').filter({ hasText: 'Reviewed quote sent to the guest.' }).waitFor();

        guest.on('response', response => {
          if (new URL(response.url()).pathname === '/api/account/summary/' && !response.ok()) {
            errors.push('Account summary HTTP ' + response.status());
          }
        });
        const summary = guest.waitForResponse(r => new URL(r.url()).pathname === '/api/account/summary/');
        await guest.goto(origin + '/accounts/');
        const account = await summary;
        assert.equal(account.status(), 200, 'Account summary HTTP ' + account.status());
        const snapshot = await account.json();
        assert.ok(snapshot.reservations.some(r => r.reviewed_quote_url), 'Issued quote absent from guest account');
        await guest.getByRole('link', { name: 'Review quote', exact: true }).click();
        await guest.getByRole('heading', { name: 'Reviewed quote', exact: true }).waitFor();
        assert((await guest.locator('body').innerText()).includes('178.25 USD'));
        assert((await guest.locator('body').innerText()).includes('do not charge or authorize your card'));
        assert.equal(await guest.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
        await guest.screenshot({ path: path.join(output, `guest-quote-${width}.jpg`), fullPage: true });
        await guest.locator('[name="property_rules_accepted"]').check();
        await guest.locator('[name="damage_terms_accepted"]').check();
        await guest.getByRole('button', { name: 'Continue to checkout', exact: true }).click();
        await guest.getByRole('alert').filter({ hasText: 'Checkout could not be opened' }).waitFor();
        await guest.screenshot({ path: path.join(output, `checkout-controlled-failure-${width}.jpg`), fullPage: true });
        assert.deepEqual(errors, []);
        results.push({ width, inquiryPaymentFree: 'PASS', currentManagerQuoteAction: 'PASS', guestReviewedQuote: 'PASS',
          explicitAcceptance: 'PASS', controlledProviderFailureRecovery: 'PASS', actualProviderCheckout: 'NOT_TESTED_HOLD',
          responsiveQuote: 'PASS', consoleErrors: errors });
      } catch (error) {
        await guest.screenshot({ path: path.join(output, `failure-guest-${width}.jpg`), fullPage: true });
        await staff.screenshot({ path: path.join(output, `failure-staff-${width}.jpg`), fullPage: true });
        fs.writeFileSync(path.join(output, `failure-${width}.json`), JSON.stringify({
          guest: await guest.locator('body').innerText(), staff: await staff.locator('body').innerText(), errors,
        }, null, 2));
        throw error;
      } finally { await guestContext.close(); await staffContext.close(); }
    }
    fs.writeFileSync(path.join(output, 'customer-booking-results.json'), JSON.stringify(results, null, 2));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
