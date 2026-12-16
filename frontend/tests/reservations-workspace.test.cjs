const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.QA_PLAYWRIGHT || 'playwright');

const origin = process.env.QA_ORIGIN;
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert(!['8000', '8001'].includes(new URL(origin).port), 'Never mutate serving comparison environments');
const output = process.argv[2];
const observations = [];

(async () => {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: process.env.QA_CHROME });
  try {
    for (const [index, width] of [1440, 834, 390].entries()) {
      const context = await browser.newContext({ viewport: { width, height: 1000 },
        extraHTTPHeaders: { DNT: '1', 'Sec-GPC': '1' }, reducedMotion: 'reduce' });
      await context.route('**/*', route => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
      let failFirstLoad = index === 0;
      await context.route(origin + '/api/ops/reservations/', route => {
        if (failFirstLoad) { failFirstLoad = false; return route.abort(); }
        return route.continue();
      });
      const page = await context.newPage();
      page.setDefaultTimeout(10000);
      const errors = [];
      page.on('pageerror', error => { errors.push(error.message); console.error('Page error', error.message); });
      await page.goto(origin + '/ops/reservations/');
      await page.locator('input[name="username"]').fill('synthetic-manager');
      await page.locator('input[name="password"]').fill('Synthetic-Workspace-Only-492!');
      await page.getByRole('button', { name: 'Log in', exact: true }).click();
      if (index === 0) await page.getByRole('button', { name: 'Retry reservations' }).click();
      await page.getByRole('heading', { name: 'Reservations Workspace' }).waitFor();
      const search = page.getByRole('textbox', { name: 'Search reservations' });
      await page.getByRole('button', { name: 'Open navigation' }).click();
      await page.locator('.dashboard-shell.is-sidebar-expanded').waitFor();
      await page.locator('.v4-sidebar-close').click();
      await page.mouse.move(width - 2, 1);
      assert.equal(await page.locator('.dashboard-shell.is-sidebar-expanded').count(), 0);

      const lastPage = page.getByRole('button', { name: /^Page \d+$/ }).last();
      const lastNumber = Number((await lastPage.getAttribute('aria-label')).split(' ')[1]);
      await lastPage.click();
      assert.equal(await page.getByRole('button', { name: `Page ${lastNumber}`, exact: true }).getAttribute('aria-current'), 'page');
      await page.getByRole('button', { name: 'Previous page' }).click();
      assert.equal(await page.getByRole('button', { name: `Page ${lastNumber - 1}`, exact: true }).getAttribute('aria-current'), 'page');
      await page.getByRole('tab', { name: /^Confirmed / }).click();
      assert((await page.locator('tbody').innerText()).includes('Existing confirmed'));
      await page.getByRole('tab', { name: /^All / }).click();
      await page.getByRole('tab', { name: /^Hold / }).click();
      assert((await page.locator('tbody').innerText()).includes('Synthetic authorized hold'));
      await page.getByRole('tab', { name: /^All / }).click();

      const filters = page.getByRole('button', { name: 'Filters', exact: true });
      const compact = !(await page.getByLabel('Channel', { exact: true }).isVisible());
      if (compact) await filters.click();
      await page.getByLabel('Channel', { exact: true }).selectOption('Airbnb');
      assert((await page.locator('tbody').innerText()).includes('Synthetic Imported'));
      assert(!(await page.locator('tbody').innerText()).includes('Synthetic Guest 00'));
      await page.getByLabel('Channel', { exact: true }).selectOption('All channels');
      await page.getByLabel('Listing', { exact: true }).selectOption('Synthetic alternate stay');
      assert((await page.locator('tbody').innerText()).includes('Synthetic Imported'));
      await page.getByLabel('Listing', { exact: true }).selectOption('All listings');
      if (compact) await filters.click();
      await search.fill('no-synthetic-match');
      await page.getByText('No reservations match these filters.', { exact: true }).waitFor();

      const guest = `Synthetic Guest ${String(index).padStart(2, '0')}`;
      await search.fill(guest);
      const downloadWait = page.waitForEvent('download');
      await page.getByRole('button', { name: 'Export', exact: true }).click();
      const download = await downloadWait;
      const csv = fs.readFileSync(await download.path(), 'utf8');
      assert(csv.includes(guest));
      assert(!csv.includes('Synthetic Imported'));
      assert(!csv.includes(`Synthetic Guest ${String((index + 1) % 3).padStart(2, '0')}`));
      assert(csv.includes('Not recorded'));
      await page.getByText(guest, { exact: true }).first().click();
      await page.locator('.ops-res-v4-detail').getByRole('heading', { name: guest, exact: true }).waitFor();
      assert.equal(await page.locator('.ops-res-v4-message-card.is-reply').count(), 0);
      assert((await page.locator('.ops-res-v4-message-panel').innerText()).includes('Synthetic inquiry only.'));
      for (const tab of ['Payments', 'Deposits', 'Documents', 'Activity', 'Messages']) {
        await page.locator('.ops-res-v4-message-panel').getByRole('button', { name: tab, exact: true }).click();
        assert(await page.locator('.ops-res-v4-message-panel').isVisible());
      }
      for (const [button, expected] of [['Mark reviewing', 'Reviewing'], ['Confirm reservation', 'Confirmed']]) {
        await page.getByRole('button', { name: button, exact: true }).click();
        await page.getByRole('button', { name: 'Apply status change' }).click();
        await page.getByRole('status').filter({ hasText: `: ${expected}.` }).waitFor();
      }
      assert((await page.locator('tbody').innerText()).includes('Not recorded'));

      await page.locator('.ops-res-v4-guest-card').getByRole('link', { name: 'Edit', exact: true }).click();
      await page.locator('#id_guests').fill('3');
      await page.locator('input[name="_save"]').click();
      await page.locator('.messagelist .success').waitFor();
      await page.goto(origin + '/ops/reservations/');
      await page.getByRole('heading', { name: 'Reservations Workspace' }).waitFor();
      await search.fill(guest);
      await page.getByText(guest, { exact: true }).first().click();
      assert((await page.locator('.ops-res-v4-guest-card').innerText()).includes('3 guests'));
      await page.getByRole('button', { name: 'Cancel reservation', exact: true }).click();
      await page.getByRole('button', { name: 'Keep current status' }).click();
      assert.equal(await page.getByRole('button', { name: 'Apply status change' }).count(), 0);
      await page.getByRole('button', { name: 'Cancel reservation', exact: true }).click();
      await page.getByRole('button', { name: 'Apply status change' }).click();
      await page.getByRole('status').filter({ hasText: ': Cancelled.' }).waitFor();
      assert.equal(await page.getByRole('button', { name: 'Confirm reservation', exact: true }).count(), 0);
      const geometry = await page.locator('.ops-res-v4-titlebar h1,.ops-res-v4-filters,.ops-res-v4-detail').evaluateAll(elements => elements.map(el => {
        const box = el.getBoundingClientRect(); return { part: el.className || el.tagName, x: box.x, right: box.right };
      }));
      console.log('Geometry', width, geometry);
      for (const box of geometry) {
        assert(box.x >= -1 && box.right <= width + 1, `Clipped ${box.part} at ${width}: ${JSON.stringify(box)}`);
      }
      await page.screenshot({ path: path.join(output, `reservations-${width}.jpg`), type: 'jpeg', fullPage: true, animations: 'disabled' });
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 2), `Page overflows at ${width}`);
      const links = await page.locator('.ops-res-v4-related-links a').evaluateAll(elements => elements.map(el => el.getAttribute('href')));
      assert(links.every(url => /\/ops\/(deposits|payments)\/\?search=MLADIS-REQ-/.test(url)));

      await search.fill('Collision candidate');
      await page.getByText('Collision candidate', { exact: true }).first().click();
      await page.getByRole('button', { name: 'Confirm reservation', exact: true }).click();
      await page.getByRole('button', { name: 'Apply status change' }).click();
      await page.getByRole('alert').filter({ hasText: 'overlap' }).waitFor();
      await page.getByRole('button', { name: 'Keep current status' }).click();
      await page.getByRole('button', { name: 'Refresh reservations' }).click();
      await page.getByRole('link', { name: 'New reservation', exact: true }).click();
      await page.locator('#id_guest_name').fill(`Synthetic Created ${width}`);
      await page.locator('#id_email').fill('created@example.test');
      await page.locator('#id_item').selectOption({ label: 'Synthetic stay' });
      await page.locator('#id_check_in').fill('2038-01-02');
      await page.locator('#id_check_out').fill('2038-01-04');
      await page.locator('#id_guests').fill('2');
      await page.getByRole('button', { name: 'Create request', exact: true }).click();
      await page.getByRole('status').filter({ hasText: 'created as a new request' }).waitFor();
      await page.goto(origin + '/ops/reservations/');
      await search.fill(`Synthetic Created ${width}`);
      await page.getByText(`Synthetic Created ${width}`, { exact: true }).first().click();
      assert((await page.locator('.ops-res-v4-guest-card').innerText()).includes('New'));
      assert.deepEqual(errors, []);
      observations.push({ width, environment: 'isolated actual Django + committed-source bundle',
        adminRole: 'regular staff, not superuser; explicit model add/change/view permissions',
        search: 'PASS', filters: 'PASS', selectionAndTabs: 'PASS', filteredExport: 'PASS', pagination: 'PASS',
        reviewingConfirmationCancellation: 'PASS', editThroughExistingAdmin: 'PASS', collision409: 'PASS',
        creationThroughModernInheritedForm: 'PASS', authorizedHoldFilter: 'PASS', loadRetry: index === 0 ? 'PASS' : 'covered at desktop',
        responsive: 'PASS', geometry, noPaymentSideEffects: 'asserted by Django after browser exits', errors });
      fs.writeFileSync(path.join(output, 'browser-results.json'), JSON.stringify(observations, null, 2));
      console.log(`PASS actual reservations ${width}px`);
      await context.close();
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
