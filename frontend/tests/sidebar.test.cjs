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
    for (const { width, height } of [
      { width: 1440, height: 900 },
      { width: 1100, height: 700 },
      { width: 1001, height: 700 },
      { width: 834, height: 700 },
      { width: 390, height: 640 },
      { width: 834, height: 480 },
    ]) {
      for (const route of ['/ops/admin/', '/ops/reservations/', '/ops/reservations/new/', '/ops/properties/']) {
        console.log(`Checking sidebar ${route} ${width}x${height}`);
        const captureName = route.includes('/new/') ? 'react' : route.includes('/admin/') ? 'admin' : route.includes('/reservations/') ? 'reservations' : 'template';
        const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1, reducedMotion: 'reduce' });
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
        const zone = await page.locator('.v4-sidebar-hover-zone').boundingBox();
        assert(zone && zone.width >= 31, 'Embedded-pane hover target must reach 28px inside the page');
        for (const control of [trigger, page.locator('.v4-new-button')]) {
          if (await control.count()) {
            assert.equal(await control.evaluate((element) => {
              const rect = element.getBoundingClientRect();
              return element.contains(document.elementFromPoint(rect.left + 2, rect.top + rect.height / 2));
            }), true, 'Hover target must not cover topbar controls');
          }
        }
        const before = await page.locator('.dashboard-main').boundingBox();
        await page.mouse.move(28, 250);
        await open();
        const after = await page.locator('.dashboard-main').boundingBox();
        assert.deepEqual(after, before, 'Overlay must not move the booking page');
        await page.screenshot({ path: path.join(output, `${captureName}-open-${width}x${height}.jpg`) });
        const nav = sidebar.locator('nav');
        const rows = await nav.locator('a').evaluateAll(elements => elements.map(element => {
          const rect = element.getBoundingClientRect();
          const label = element.querySelector('.modern-admin-nav-label');
          return { left: rect.left, width: rect.width, height: rect.height, labelClipped: label.scrollWidth > label.clientWidth + 1 };
        }));
        for (const row of rows) {
          assert(row.width >= 180, 'Every menu item must occupy one readable full-width row at normal zoom');
          assert(row.height >= 40 && row.height <= 54, 'Menu rows must neither collapse nor stretch with viewport height');
          assert.equal(row.labelClipped, false, 'Menu labels must not be clipped');
        }
        const space = await sidebar.evaluate(element => {
          const nav = element.querySelector('nav');
          const user = element.querySelector('.v4-sidebar-user');
          const expectedBottom = getComputedStyle(user).display === 'none' ? element.getBoundingClientRect().bottom - parseFloat(getComputedStyle(element).paddingBottom) : user.getBoundingClientRect().top;
          return expectedBottom - nav.getBoundingClientRect().bottom;
        });
        assert(space <= 24, 'Menu must use available height rather than a hidden 58vh box');
        const last = nav.locator('a').last();
        await nav.hover();
        await page.mouse.wheel(0, 2000);
        await page.waitForFunction(() => {
          const nav = document.querySelector('.v4-command-sidebar nav');
          const links = nav.querySelectorAll('a');
          const rect = links[links.length - 1].getBoundingClientRect();
          return rect.bottom <= nav.getBoundingClientRect().bottom + 1;
        });
        assert.equal(await last.evaluate(element => {
          const rect = element.getBoundingClientRect();
          const navRect = element.closest('nav').getBoundingClientRect();
          return rect.top >= navRect.top - 1 && rect.bottom <= navRect.bottom + 1 && element.contains(document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2));
        }), true, 'Last navigation item must be scrollable into view and clickable');
        await page.screenshot({ path: path.join(output, `${captureName}-scrolled-${width}x${height}.jpg`) });
        await page.keyboard.press('Escape');
        await closed();
        await page.mouse.move(width - 5, 500);
        await closed();
        // Exercise leaving the edge before entering the animated panel.
        await page.mouse.move(1, height - 50);
        await page.mouse.move(width - 5, height - 50);
        await closed();
        // A pointer click/focus in the menu must not latch it open.
        await page.mouse.move(28, 250);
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
        await page.waitForFunction(() => document.querySelector('.v4-command-sidebar')?.contains(document.activeElement));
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
        for (const field of await page.locator('.ops-entry-field input,.ops-entry-field select').all()) {
          await field.scrollIntoViewIfNeeded();
          assert.equal(await field.evaluate((element) => {
            const rect = element.getBoundingClientRect();
            return element.contains(document.elementFromPoint(rect.left + 2, rect.top + rect.height / 2));
          }), true, 'Hover target must not cover reservation fields');
        }
        await page.screenshot({ path: path.join(output, `${captureName}-closed-${width}x${height}.jpg`) });
        assert.deepEqual(errors, []);
        results.push({ width, height, route, normalZoom: '100%', readableSingleColumn: 'PASS', lastItemReachable: 'PASS', availableHeightUsed: 'PASS', insetHoverAt28px: 'PASS', headerAndFormTargetsUncovered: 'PASS', hoverOpen: 'PASS', pointerLeave: 'PASS', fastEdgeLeave: 'PASS', pointerFocusDoesNotPin: 'PASS', keyboardAndEscape: 'PASS', fixedOverlayNoLayoutShift: 'PASS', fields, consoleErrors: errors });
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
