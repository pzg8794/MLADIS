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
      await page.goto(origin + '/ops/reservations/');
      await page.locator('input[name="username"]').fill('entry-manager');
      await page.locator('input[name="password"]').fill('Synthetic-Entry-Only-492!');
      await page.getByRole('button', { name: 'Log in', exact: true }).click();
      const createLink = page.getByRole('link', { name: 'New reservation', exact: true });
      assert.equal(await createLink.getAttribute('href'), '/ops/reservations/new/');
      await createLink.click();
      await page.getByRole('heading', { name: 'New reservation', exact: true }).waitFor();
      assert.equal(await page.locator('#id_guest_name').inputValue(), '');
      assert.equal(await page.locator('#id_email').inputValue(), '');
      assert.equal(await page.locator('input[name="status"],input[name="total_cents"],input[name="user"]').count(), 0);
      await page.locator('#id_guest_name').fill(`Synthetic Entry ${width}`);
      await page.locator('#id_email').fill(`entry-${width}@example.test`);
      await page.locator('#id_item').selectOption({ label: 'Synthetic G-101' });
      await page.locator('#id_check_in').fill('2038-01-02');
      await page.locator('#id_check_out').fill('2038-01-06');
      await page.locator('#id_guests').fill('8');
      const invalid = page.waitForResponse((response) => response.url() === origin + '/ops/reservations/new/' && response.request().method() === 'POST');
      await page.getByRole('button', { name: 'Create request', exact: true }).click();
      assert.equal((await invalid).status(), 422);
      await page.locator('.ops-entry-error-summary').waitFor();
      assert.equal(await page.locator('#id_guests').inputValue(), '8');
      assert.equal(await page.locator('#id_guest_name').inputValue(), `Synthetic Entry ${width}`);
      assert.equal(await page.locator('#id_guests').getAttribute('aria-invalid'), 'true');
      assert.equal(await page.locator('.ops-entry-error-summary').evaluate((element) => element === document.activeElement), true);
      if (width === 390) await page.screenshot({ path: path.join(output, 'entry-invalid-390.jpg'), fullPage: true });

      await page.locator('#id_guests').fill('2');
      await page.locator('#id_check_in').fill('2039-01-02');
      await page.locator('#id_check_out').fill('2039-01-05');
      await page.getByRole('button', { name: 'Check dates', exact: true }).click();
      await page.getByText('Dates unavailable', { exact: true }).waitFor();
      const blocked = page.waitForResponse((response) => response.url() === origin + '/ops/reservations/new/' && response.request().method() === 'POST');
      await page.getByRole('button', { name: 'Create request', exact: true }).click();
      assert.equal((await blocked).status(), 422);
      await page.locator('.ops-entry-field-error').filter({ hasText: 'not available' }).waitFor();
      assert.equal(await page.locator('#id_check_in').inputValue(), '2039-01-02');

      await page.locator('#id_item').selectOption({ label: 'Synthetic combined' });
      await page.locator('#id_check_in').fill('2038-01-02');
      await page.locator('#id_check_out').fill('2038-01-06');
      await page.locator('#id_guests').fill('14');
      await page.locator('#id_message').fill('Synthetic guest request only.');
      await page.getByRole('button', { name: 'Check dates', exact: true }).click();
      await page.getByText('Calendar confirmation required', { exact: true }).waitFor();
      assert.equal(await page.locator('#id_guests').getAttribute('max'), '14');
      await page.locator('#id_item').selectOption({ label: 'Synthetic G-102' });
      await page.getByText('Availability not checked', { exact: true }).waitFor();
      await page.locator('#id_item').selectOption({ label: 'Synthetic combined' });
      await page.getByRole('button', { name: 'Check dates', exact: true }).click();
      await page.getByText('Calendar confirmation required', { exact: true }).waitFor();
      assert((await page.locator('.ops-entry-summary').innerText()).includes('4 nights'));
      const geometry = await page.locator('.ops-entry-heading,.ops-entry-form,.ops-entry-summary,input:not([type=hidden]),select,textarea').evaluateAll((elements) => elements.map((element) => {
        const box = element.getBoundingClientRect(); return { tag: element.tagName, left: box.left, right: box.right };
      }));
      for (const box of geometry) { assert(box.left >= -1, JSON.stringify(box)); assert(box.right <= width + 1, JSON.stringify(box)); }
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
      assert.equal(await page.locator('img').evaluateAll((images) => images.filter((image) => !image.complete || !image.naturalWidth).length), 0);
      await page.screenshot({ path: path.join(output, `entry-${width}.jpg`), fullPage: true });

      await page.getByRole('button', { name: 'Create request', exact: true }).click();
      await page.getByRole('heading', { name: 'Reservations Workspace' }).waitFor();
      await page.getByRole('status').filter({ hasText: 'created as a new request' }).waitFor();
      assert((await page.locator('.ops-res-v4-guest-card').innerText()).includes(`Synthetic Entry ${width}`));
      assert((await page.locator('.ops-res-v4-guest-card').innerText()).includes('New'));
      assert((await page.locator('.ops-res-v4-message-panel').innerText()).includes('Synthetic guest request only.'));
      await page.reload();
      await page.getByRole('heading', { name: 'Reservations Workspace' }).waitFor();
      assert.deepEqual(errors, []);
      results.push({ width, inheritedErrorsAndRetention: 'PASS', realAvailabilityAndCollision: 'PASS',
        createAndSelect: 'PASS', postRedirectReload: 'PASS', contextAndSummary: 'PASS', responsive: 'PASS',
        noBrokenImages: 'PASS', consoleErrors: errors, geometry });
      await context.close();
    }
    fs.writeFileSync(path.join(output, 'entry-browser-results.json'), JSON.stringify(results, null, 2));
  } finally { await browser.close(); }
})().catch((error) => { console.error(error); process.exitCode = 1; });
