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
      await page.goto(origin + '/ops/customers/');
      await page.locator('input[name="username"]').fill('guest-manager');
      await page.locator('input[name="password"]').fill('Synthetic-Guest-Only-749!');
      await page.getByRole('button', { name: 'Log in', exact: true }).click();
      const fit = async label => {
        const overflow = await page.evaluate(() => [...document.querySelectorAll('html,.ops-cx-page,.ops-cx-card,.ops-cx-editor')]
          .filter(el => el.scrollWidth > el.clientWidth + 2).map(el => [el.className, el.scrollWidth, el.clientWidth]));
        assert.deepEqual(overflow, [], width + ' ' + label + ': ' + JSON.stringify(overflow));
      };
      const shot = label => page.screenshot({path: path.join(output, width + '-' + label + '.png')});
      const click = selector => page.locator(selector).first().click();
      await page.locator('#guest-search').waitFor();
      await page.waitForLoadState('load');
      await fit('directory');
      await page.goto(origin + '/ops/customers/?page_size=25');
      const verifyPager = async () => {
        const state = await page.evaluate(() => {
          const pane = document.querySelector('[aria-label="Guests table"]');
          const pager = document.querySelector('.ops-cx-pagination');
          const footer = document.querySelector('.ops-cx-footer');
          const root = document.querySelector('.ops-cx-page');
          const top = pager.getBoundingClientRect().top;
          pane.scrollTop = pane.scrollHeight;
          return {
            scrolled: pane.scrollTop > 0,
            fixed: pager.getBoundingClientRect().top === top,
            visible: pager.getBoundingClientRect().bottom <= innerHeight &&
              footer.getBoundingClientRect().top >= pane.getBoundingClientRect().bottom - 1,
            outer: root.scrollHeight - root.clientHeight,
            height: pane.clientHeight,
            clipped: pager.scrollWidth > pager.clientWidth
          };
        });
        assert.ok(state.scrolled && state.fixed && state.visible && !state.clipped &&
          state.outer <= 1 && state.height >= 100, JSON.stringify({width, state}));
      };
      await verifyPager();
      await Promise.all([page.waitForNavigation(), click('[aria-label="Next page"]')]);
      await page.getByRole('navigation', {name:'Pagination'}).getByText('2', {exact:true}).waitFor();
      assert.equal(await page.locator('[aria-current="page"].ops-cx-page-btn').innerText(), '2');
      await verifyPager();
      await Promise.all([page.waitForNavigation(), click('[aria-label="Previous page"]')]);
      assert.equal(await page.locator('.ops-cx-page-btn.is-active').innerText(), '1');
      for (const [w, h] of [[871,1256],[1040,720],[390,667],[320,568],[width,1000]]) {
        await page.setViewportSize({width:w, height:h});
        await verifyPager();
      }
      // Only Google is simulated. The browser posts through the real staff view and CSRF middleware.
      const gmail = page.getByRole('button', {name: 'Load from Gmail'});
      const scope = 'https://www.googleapis.com/auth/gmail.readonly';
      await context.route('https://accounts.google.com/gsi/client', route => route.fulfill({
        contentType: 'text/javascript', body: `window.google = {accounts:{oauth2:{initTokenClient(options) {
          if (options.scope !== '${scope}' || options.include_granted_scopes !== false ||
              options.prompt !== 'select_account') throw Error('scope');
          return {requestAccessToken() {
            if (!window.attempted) options.error_callback({type: 'popup_closed'});
            else options.callback({scope:options.scope, access_token:'fixture'});
            window.attempted = true;
          }};
        }}}};`
      }));
      const reads = [];
      const queries = [];
      let deny = true;
      await context.route('https://gmail.googleapis.com/**', async route => {
        const url = new URL(route.request().url());
        assert.equal(route.request().headers().authorization, 'Bearer fixture');
        assert.equal(route.request().method(), 'GET');
        if (url.pathname.endsWith('/profile')) return route.fulfill({json:{emailAddress:'host@example.test'}});
        if (url.pathname.endsWith('/messages')) {
          assert.match(url.searchParams.get('q'), /from:airbnb.com/);
          if (deny) return route.fulfill({status:403, json:{error:{errors:[{reason:'insufficientPermissions'}]}}});
          queries.push(url.searchParams.get('q'));
          if (width === 390) return route.fulfill({status:204});
          return route.fulfill({json: url.searchParams.get('pageToken')
            ? {messages:[{id:'cancel'}]} : {messages:[{id:'en'}, {id:'es'}, {id:'forged'}, {id:'held'}], nextPageToken:'next'}});
        }
        const id = url.pathname.split('/').pop();
        reads.push([id, Date.now()]);
        if (reads.length === 2) return route.fulfill({status:403, json:{error:{errors:[{reason:'userRateLimitExceeded'}]}}});
        const code = id === 'en' ? 'HM11111111' : id === 'es' ? 'HM22222222' : 'HM33333333';
        const subject = id === 'cancel' ? 'Reservation canceled' : id === 'es' ?
          'Reserva confirmada - Ejemplo Dos llega hoy' : 'Reservation confirmed - Test One arrives today';
        const dates = id === 'es' ? 'Check-in mar 2 de enero de 2040 Check-out jue 4 de enero de 2040'
          : 'Check-in Checkout Mon, Oct 5 Wed, Oct 7';
        const data = Buffer.from(code + ' private@example.test airbnb.com/rooms/123 ' + dates).toString('base64url');
        return route.fulfill({json:{internalDate:'1790812800000', payload:{headers:[
          {name:'From',value:'Airbnb <automated@airbnb.com>'}, {name:'Subject',value:subject},
          {name:'Authentication-Results',value:'mx.google.com; dmarc=' + (id === 'forged' ? 'fail' : 'pass') + ' header.from=airbnb.com'}
        ],parts:[{mimeType:id === 'es' ? 'text/html' : 'text/plain', body:{data}}]}}});
      });
      await gmail.click();
      await page.getByText(/Google did not connect/).waitFor();
      await gmail.click();
      await page.getByText(/Google refused this Gmail request/).waitFor();
      assert.equal(reads.length, 0);
      deny = false;
      await gmail.click();
      if (width === 1440) await page.getByText(/Gmail is busy/).waitFor();
      assert.equal(await page.locator('.ops-cx-preview').count(), 0);
      await page.getByText(/new notices checked/).waitFor();
      if (width === 1440) {
        assert.deepEqual(reads.map(([id]) => id), ['en','es','es','forged','held','cancel']);
        assert.ok(reads[2][1] - reads[1][1] >= 980);
        assert.ok(reads[5][1] - reads[0][1] >= 3400);
        assert.ok(queries.every(q => !q.includes('after:')));
      } else {
        assert.equal(reads.length, 0);
        assert.ok(queries.length && queries.every(q => /after:\d+/.test(q)));
        await page.getByText(/Update. 0 new notices checked/).waitFor();
      }
      const rows = page.locator('.ops-cx-preview li');
      assert.equal(await rows.count(), 2);
      assert.match(await rows.first().textContent(), /Review missing or unsupported fields/);
      assert.match(await page.locator('[name=records]').inputValue(), /Wed, Oct 7/);
      assert.match(await rows.last().textContent(), /Ejemplo Dos/);
      assert.doesNotMatch(await page.locator('[name=records]').inputValue(), /private@|HM33333333/);
      await fit('gmail');
      await page.getByRole('link', {name:'Cancel'}).click();
      await page.getByRole('link', {name:'Load Airbnb guests'}).click();
      await page.fill('#guest-records', 'Confirmation code,Guest,Listing ID,Check-in,Check-out\nHM11111111,Example Guest,123,2025-01-01,2025-01-04');
      await click('button[value=preview]');
      await page.locator('.ops-cx-preview').waitFor();
      assert.equal(await page.locator('button[value=apply]').count(), 0);
      await fit('import');
      await page.getByRole('link', {name:'Cancel'}).click();
      await page.fill('#guest-search', 'Sample Visitor');
      await Promise.all([page.waitForNavigation(), click('#guest-filters button')]);
      await click('.ops-cx-check');
      assert.match(await page.locator('#guest-export').getAttribute('href'), /selected=/);
      await page.getByRole('link', {name:'Sample Visitor', exact:true}).click();
      await page.locator('#guest-details').waitFor();
      await fit('details');
      const noOverlap = () => page.evaluate(() => {
        const agent = document.querySelector('.ops-cx-agent').getBoundingClientRect();
        const details = document.querySelector('#guest-details').getBoundingClientRect();
        return agent.top >= details.bottom || agent.left >= details.right;
      });
      for (const size of [1240, 980, 739, 390, 320, width]) {
        await page.setViewportSize({width:size, height:900});
        await fit('resized ' + size);
        assert.ok(await noOverlap(), 'Guest details overlap at ' + size);
      }
      await page.locator('.ops-cx-agent').focus();
      await click('[data-suggest]');
      assert.match(await page.inputValue('#guest-body'), /^Hi Sample/);
      await page.selectOption('#guest-channel', width === 834 ? 'whatsapp' : 'sms');
      await page.selectOption('#guest-thread', {index:1});
      assert.ok(await page.locator('[data-thread-stay]:visible').count() > 0);
      await page.fill('#guest-body', 'Synthetic arrival instructions');
      await click('[data-review]');
      await click('[data-consent]');
      await page.selectOption('#guest-notice-time', {index:1});
      assert.ok(await page.locator('[data-portal-send]').isDisabled());
      await click('[data-consent]');
      assert.ok(await page.locator('[data-send]').isDisabled());
      await fit('schedule');
      if (width === 390) {
        await click('[data-cancel]');
      } else {
        await click('[data-portal-send]');
        await page.getByText('Scheduled for reservation confirmation.', {exact:true}).first().waitFor();
      }
      await page.selectOption('#guest-channel', 'email');
      await page.selectOption('#guest-thread', {index:0});
      await page.fill('#guest-body', '');
      await click('[data-tab="documents"]');
      for (const [tab, text] of Object.entries({documents:'Marketing consent', payments:'QA-paid', deposits:'Synthetic G-101', activity:'Reservation', messages:'Arrival question'})) {
        await click('[data-tab="' + tab + '"]');
        const panel = page.locator('#guest-' + tab);
        assert.ok(await panel.isVisible());
        assert.ok((await panel.innerText()).includes(text), tab);
      }
      await click('.ops-cx-linked-row a');
      await page.locator('.reservations-workspace, .reservations-v4, [class*="reservation"]').first().waitFor();
      assert.match(page.url(), /ops\/reservations\//);
      await page.goBack();
      await page.getByRole('link', {name:/Add Guest/}).click();
      await page.fill('#id_name', 'Sample ' + width);
      await click('.ops-cx-editor button');
      await page.locator('.errorlist').first().waitFor();
      assert.equal(await page.inputValue('#id_name'), 'Sample ' + width);
      await page.fill('#id_email', 'guest' + width + '@example.test');
      const phone = '+120255501' + String(width).slice(-2);
      await page.fill('#id_phone', phone);
      await fit('editor');
      await shot('editor');
      await click('.ops-cx-editor button');
      await click('.ops-cx-profile-link');
      await page.selectOption('#id_segment', 'vip');
      await page.fill('#id_notes', '#return');
      await click('.ops-cx-editor button');
      await page.locator('#guest-body').fill('Synthetic reply ' + width);
      await click('[data-draft]');
      await page.getByText('Draft saved for this session.', {exact: true}).first().waitFor();
      await page.reload();
      assert.equal(await page.inputValue('#guest-body'), 'Synthetic reply ' + width);
      for (const channel of ['sms', 'whatsapp']) {
        await page.selectOption('#guest-channel', channel);
        await click('[data-review]');
        assert.ok(await page.locator('[data-send]').isDisabled());
        await click('[data-consent]');
        await click('[data-send]');
        await page.locator('[data-open]').waitFor();
        assert.equal(await page.locator('[data-open]').getAttribute('href'),
          channel === 'sms' ? 'sms:' + phone : 'https://wa.me/' + phone.slice(1));
        assert.ok(await page.locator('.ops-cx-compose dialog').evaluate(el => el.scrollWidth <= el.clientWidth + 1));
        await fit(channel);
        await shot(channel);
        await click('[data-copy]');
        await page.getByText(/^Copied\. Paste/).waitFor();
        await click('[data-cancel]');
        assert.equal(await page.inputValue('#guest-body'), 'Synthetic reply ' + width);
      }
      await page.selectOption('#guest-channel', 'email');
      await click('.ops-cx-compose-actions .ops-cx-btn--primary');
      await click('[data-cancel]');
      await click('.ops-cx-compose-actions .ops-cx-btn--primary');
      await click('[data-send]');
      await page.getByText('Email accepted by the mail service.', {exact: true}).first().waitFor();
      await page.locator('#guest-details').scrollIntoViewIfNeeded();
      await fit('saved');
      await shot('saved');
      await page.fill('#guest-search', 'Sample ' + width);
      await Promise.all([page.waitForNavigation(), click('#guest-filters button')]);
      await page.locator('.ops-cx-guest-name').first().waitFor();
      await Promise.all([page.waitForNavigation(), page.getByRole('link', {name:/^VIP /}).click()]);
      assert.equal(await page.locator('.ops-cx-row').count(), 1);
      assert.deepEqual(errors, []);
      results.push({width, create:true, edit:true, tabs:5, draft:true, outbox:true, errors});
      console.log(JSON.stringify(results.at(-1)));
      await context.close();
    }
    fs.writeFileSync(path.join(output, 'results.json'), JSON.stringify(results));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
