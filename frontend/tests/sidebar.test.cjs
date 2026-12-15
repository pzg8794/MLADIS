const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.QA_PLAYWRIGHT || 'playwright');

const origin = process.env.QA_ORIGIN;
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert(!['8000', '8001'].includes(new URL(origin).port));
const output = process.argv[2];

(async () => {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: process.env.QA_CHROME });
  const results = [];
  try {
    for (const width of [1440, 834, 390]) {
      for (const route of ['/ops/reservations/new/', '/ops/properties/']) {
        const context = await browser.newContext({ viewport: { width, height: 1000 }, reducedMotion: 'reduce' });
        await context.route('**/*', (request) => new URL(request.request().url()).origin === origin ? request.continue() : request.abort());
        const page = await context.newPage();
        page.setDefaultTimeout(8000);
        const errors = [];
        page.on('pageerror', (error) => errors.push(error.message));
        await page.goto(origin + route);
        await page.locator('[name=username]').fill('sidebar-manager');
        await page.locator('[name=password]').fill('Synthetic-Sidebar-Only-492!');
        await page.getByRole('button', { name: 'Log in', exact: true }).click();
        const sidebar = page.locator('.v4-command-sidebar');
        const trigger = page.locator('.v4-commandbar button[aria-controls]');
        const closed = async () => {
          await page.waitForFunction(() => {
            const element = document.querySelector('.v4-command-sidebar');
            return element && getComputedStyle(element).visibility === 'hidden';
          });
          assert.equal(await trigger.getAttribute('aria-expanded'), 'false');
          assert.equal(await sidebar.evaluate((element) => getComputedStyle(element).position), 'fixed');
        };
        const open = async () => {
          await page.waitForFunction(() => {
            const element = document.querySelector('.v4-command-sidebar');
            return element && element.classList.contains('is-expanded') && element.getBoundingClientRect().left >= -1;
          });
          assert.equal(await trigger.getAttribute('aria-expanded'), 'true');
        };
        await page.mouse.move(width - 5, 500);
        await closed();
        const before = await page.locator('.dashboard-main').boundingBox();
        await page.mouse.move(2, 250);
        await open();
        const after = await page.locator('.dashboard-main').boundingBox();
        assert.deepEqual(after, before, 'Overlay must not move the booking page');
        await page.screenshot({ path: path.join(output, `${route.includes('new') ? 'react' : 'template'}-open-${width}.jpg`) });
        await page.keyboard.press('Escape');
        await closed();
        await page.mouse.move(width - 5, 500);
        await closed();
        // Exercise leaving the edge before entering the animated panel.
        await page.mouse.move(1, 600);
        await page.mouse.move(width - 5, 600);
        await closed();
        // A pointer click/focus in the menu must not latch it open.
        await page.mouse.move(2, 250);
        await open();
        await page.locator('.v4-command-sidebar nav a').first().focus();
        await page.mouse.click(244, 90);
        await page.mouse.move(width - 5, 500);
        await closed();
        await trigger.click();
        await open();
        await page.mouse.move(width - 5, 500);
        await closed();
        await trigger.focus();
        await page.keyboard.press('ArrowDown');
        await open();
        assert.equal(await sidebar.evaluate((element) => element.contains(document.activeElement)), true);
        await page.keyboard.press('Tab');
        assert.equal(await sidebar.evaluate((element) => element.contains(document.activeElement)), true);
        await page.keyboard.press('Escape');
        await closed();
        assert.equal(await trigger.evaluate((element) => element === document.activeElement), true);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
        const fields = await page.locator('.ops-entry-field input,.ops-entry-field select').evaluateAll(elements => elements.map(element => {
          const rect = element.getBoundingClientRect(); return { id: element.id, left: rect.left, right: rect.right };
        }));
        for (const field of fields) {
          assert(field.left >= -1 && field.right <= width + 1, `Clipped booking field: ${JSON.stringify(field)}`);
        }
        await page.screenshot({ path: path.join(output, `${route.includes('new') ? 'react' : 'template'}-closed-${width}.jpg`) });
        assert.deepEqual(errors, []);
        results.push({ width, route, hoverOpen: 'PASS', pointerLeave: 'PASS', fastEdgeLeave: 'PASS', pointerFocusDoesNotPin: 'PASS', keyboardAndEscape: 'PASS', fixedOverlayNoLayoutShift: 'PASS', fields, consoleErrors: errors });
        await context.close();
      }
    }
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    await context.route('**/*', (request) => new URL(request.request().url()).origin === origin ? request.continue() : request.abort());
    const page = await context.newPage();
    await page.goto(origin + '/ops/reservations/new/');
    await page.locator('[name=username]').fill('sidebar-manager');
    await page.locator('[name=password]').fill('Synthetic-Sidebar-Only-492!');
    await page.getByRole('button', { name: 'Log in', exact: true }).tap();
    await page.getByRole('button', { name: 'Open navigation', exact: true }).tap();
    await page.locator('.v4-command-sidebar.is-expanded').waitFor();
    await page.touchscreen.tap(350, 300);
    await page.waitForFunction(() => getComputedStyle(document.querySelector('.v4-command-sidebar')).visibility === 'hidden');
    results.push({ width: 390, input: 'touch', tapOpenAndOutsideDismiss: 'PASS' });
    await context.close();
    fs.writeFileSync(path.join(output, 'sidebar-results.json'), JSON.stringify(results, null, 2));
  } finally { await browser.close(); }
})().catch((error) => { console.error(error); process.exitCode = 1; });
