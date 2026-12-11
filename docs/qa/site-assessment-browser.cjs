const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');

const mode = process.argv[2];
const out = process.argv[3];
const live = mode === 'public';
const logoutOnly = mode === 'logout';
const contrastOnly = mode === 'booking-contrast';
assert(live || mode === 'fixture' || logoutOnly || contrastOnly);
const contrastExpectation = process.env.MLADIS_QA_CONTRAST_EXPECTATION;
if (contrastOnly) assert(['baseline','corrected'].includes(contrastExpectation) && process.env.MLADIS_AXE_PATH);
const origin = live ? 'https://mladis.com' : 'http://127.0.0.1:8173';
const widths = [['desktop', 1440, 1000], ['tablet', 834, 1112], ['mobile', 390, 844]];
const stays = [
  ['G-101', 'mladis-santo-domingo-guest-home'],
  ['G-102', 'mladis-three-bedroom-vacation-home'],
  ['Combined', 'mladis-santo-domingo-vacation-home'],
];
const nextDay = offset => new Date(Date.now() + offset * 864e5).toISOString().slice(0, 10);
const secret = 'Local-fixture-583935';
fs.mkdirSync(out, {recursive: true});
const report = {mode, origin, cases: [], blockedWrites: 0, blockedThirdParty: 0, pageErrors: [], mainOriginHttpErrors: []};
let browser;

async function run(key, fn) {
  try {
    const evidence = await fn();
    report.cases.push({key, result: 'PASS', evidence});
    console.log('PASS', key, JSON.stringify(evidence ?? ''));
    return evidence;
  } catch (err) {
    const error = String(err.message).slice(0, 1100);
    report.cases.push({key, result: 'FAIL', error});
    console.log('FAIL', key, error);
    return undefined;
  }
}

async function context(viewport) {
  const c = await browser.newContext({ viewport, extraHTTPHeaders: {DNT: '1'}, serviceWorkers: 'block',
    ...(contrastOnly && {reducedMotion:'reduce'}) });
  await c.route('**/*', async route => {
    const req = route.request();
    if (!req.url().startsWith(origin + '/')) {
      report.blockedThirdParty++;
      return route.abort();
    }
    if ((live || contrastOnly) && !['GET', 'HEAD'].includes(req.method())) {
      report.blockedWrites++;
      return route.abort();
    }
    return route.continue();
  });
  const page = await c.newPage();
  page.setDefaultTimeout(6500);
  page.on('pageerror', err => report.pageErrors.push(err.message.slice(0, 220)));
  page.on('response', res => {
    if (res.status() >= 400 && res.url().startsWith(origin + '/')) {
      report.mainOriginHttpErrors.push([res.request().method(), new URL(res.url()).pathname, res.status()]);
    }
  });
  return {c, page};
}

async function ready(page, url, selector) {
  const response = await page.goto(origin + url, {waitUntil: 'domcontentloaded'});
  assert.equal(response.status(), 200);
  await page.locator(selector).first().waitFor();
  const cookies = page.getByRole('button', {name: 'Necessary only'});
  if (await cookies.isVisible()) await cookies.click();
}

async function visual(page, key) {
  await page.screenshot({path: path.join(out, key + '.png'), animations: 'disabled'});
  const metrics = await page.evaluate(() => ({
    width: innerWidth,
    scrollWidth: document.documentElement.scrollWidth,
    main: document.querySelectorAll('main').length,
    language: document.documentElement.lang,
    emptyActionNames: [...document.querySelectorAll('a[href], button:not([disabled])')].filter(e =>
      e.getBoundingClientRect().width && !e.textContent.trim() && !e.getAttribute('aria-label') &&
      !e.getAttribute('aria-labelledby') && !e.getAttribute('title') && !e.querySelector('img[alt]:not([alt=""])')
    ).length,
    failedSameOriginImages: [...document.images].filter(e =>
      e.currentSrc.startsWith(location.origin + '/') && e.complete && !e.naturalWidth
    ).length,
  }));
  assert(metrics.scrollWidth <= metrics.width + 1, JSON.stringify(metrics));
  assert.equal(metrics.failedSameOriginImages, 0, JSON.stringify(metrics));
  return metrics;
}

async function accessibility(page, key) {
  if (!process.env.MLADIS_AXE_PATH) return;
  await page.addScriptTag({path: process.env.MLADIS_AXE_PATH});
  const result = await page.evaluate(async () => {
    const {violations, passes, incomplete} = await window.axe.run({runOnly: {type:'tag', values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});
    return {
      passes: passes.length,
      incomplete: incomplete.length,
      violations: violations.map(v => ({id:v.id, impact:v.impact, affected:v.nodes.length,
        examples:v.nodes.slice(0,4).map(n => n.target),
        ...(v.id === 'color-contrast' && {colors:v.nodes.map(n => n.any.find(c => c.id === 'color-contrast')?.data)})})),
    };
  });
  (report.accessibility ??= {})[key] = result;
}

async function bookingContrast(page, label) {
  for (const [name, route] of [['home','/'], ['g101','/stays/' + stays[0][1] + '/']]) {
    const key = label + '-' + name;
    await run(key, async () => {
      await ready(page, route, '#booking form');
      const cta = page.locator('.public-hero__actions a[href="#booking"]');
      await cta.waitFor();
      await cta.evaluate(el => {
        const animations = [];
        for (let node = el; node; node = node.parentElement) animations.push(...node.getAnimations());
        return Promise.all(animations.filter(a => a.effect.getComputedTiming().endTime < Infinity).map(a => a.finished));
      });
      await accessibility(page, key);
      const target = report.accessibility[key].violations.some(rule =>
        rule.id === 'color-contrast' && rule.examples.some(sel => sel.join(' ').includes('public-hero__actions')));
      await page.screenshot({path:path.join(out,key+'-default.png'),animations:'disabled'});
      await page.keyboard.press('Tab');
      for (let i = 0; !(await cta.evaluate(el => el === document.activeElement)) && i < 80; i++) {
        await page.keyboard.press('Tab');
      }
      await cta.evaluate(el => Promise.all(el.getAnimations().map(animation => animation.finished)));
      const style = await cta.evaluate(el => {
        const s = getComputedStyle(el);
        const lum = rgb => {
          const channels = rgb.match(/[\d.]+/g).slice(0,3).map(x => Number(x) / 255);
          return channels.reduce((sum, x, i) => sum + (x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4)
            * [.2126,.7152,.0722][i], 0);
        };
        const ratio = (left,right) => {
          const sorted = [lum(left),lum(right)].sort((a,b) => b-a);
          return (sorted[0]+.05)/(sorted[1]+.05);
        };
        return {foreground:s.color,background:s.backgroundColor,contrast:ratio(s.color,s.backgroundColor),
          keyboardFocus:el === document.activeElement && el.matches(':focus-visible'),
          outline:s.outlineStyle,outlineWidth:s.outlineWidth,outlineOffset:s.outlineOffset,
          outlineColor:s.outlineColor,focusShadow:s.boxShadow,
          fillVsWhite:ratio(s.backgroundColor,'rgb(255,255,255)'),
          outlineVsWhite:ratio(s.outlineColor,'rgb(255,255,255)')};
      });
      assert(style.keyboardFocus,'CTA was not keyboard reachable');
      await page.screenshot({path:path.join(out,key+'-focus.png'),animations:'disabled'});
      await page.keyboard.press('Enter');
      await page.waitForURL(url => url.hash === '#booking');
      const form = page.locator('#booking form.public-booking-form');
      assert(/no payment or deposit is collected/i.test(await form.innerText()));
      if (name === 'g101') assert((await form.locator('[name=item] option:checked').innerText()).includes('G-101'));
      const layout = await page.evaluate(() => ({width:innerWidth,scrollWidth:document.documentElement.scrollWidth}));
      assert(layout.scrollWidth <= layout.width+1, 'Horizontal overflow');
      (report.contrastObservations ??= {})[key] = {target,style};
      if (contrastExpectation === 'baseline') {
        assert(target && style.contrast < 4.5, 'Baseline must reproduce the defect');
      } else {
        assert(!target && style.contrast >= 4.5, 'CTA must meet text contrast without an axe violation');
        assert(style.outline === 'solid' && parseFloat(style.outlineWidth) >= 2 &&
          parseFloat(style.outlineOffset) === 2 && /^rgb\(255, 255, 255\) 0px 0px 0px 2px$/.test(style.focusShadow) &&
          style.fillVsWhite >= 3 && style.outlineVsWhite >= 3, 'CTA needs a visible two-tone focus indicator');
      }
      return {targetAxeViolation:target,style,layout,bookingHash:'#booking',paymentFree:true};
    });
  }
}

async function publicChecks(page, label) {
  await run(label + '.home-navigates', async () => {
    await ready(page, '/', '#booking form');
    await page.getByRole('heading', {name: /ask first, then book with confidence/i}).waitFor();
    const explore = page.getByRole('link', {name: /explore stays/i}).first();
    await explore.focus();
    await page.keyboard.press('Enter');
    assert(new URL(page.url()).hash);
    if (label === 'desktop') {
      const bundle = await page.locator('script[src*="/assets/app."][src*=".js"]').first().getAttribute('src');
      const res = await page.request.get(new URL(bundle, origin).href);
      assert.equal(res.status(), 200);
      const css = await page.locator('link[href*="/assets/app."][href*=".css"]').first().getAttribute('href');
      const cssRes = await page.request.get(new URL(css, origin).href);
      assert.equal(cssRes.status(), 200);
      report.bundle = {
        js: crypto.createHash('sha256').update(await res.body()).digest('hex'),
        css: crypto.createHash('sha256').update(await cssRes.body()).digest('hex'),
      };
    }
    const metrics = await visual(page, label + '-home');
    await accessibility(page, label + '-home');
    return metrics;
  });
  for (const [key, slug] of stays) {
    await run(label + '.stay.' + key, async () => {
      await ready(page, '/stays/' + slug + '/', '#booking form');
      const form = page.locator('#booking form.public-booking-form');
      const field = name => form.locator('[name="' + name + '"]');
      const selected = await field('item').locator('option:checked').innerText();
      assert(key === 'Combined' ? !/G-10[12]/.test(selected) : selected.includes(key), selected);
      assert(/no payment or deposit is collected/i.test(await form.innerText()));
      const expectAvailability = page.waitForResponse(r => new URL(r.url()).pathname === '/api/public/stay-availability/');
      await field('check_in').fill(nextDay(105));
      await field('check_out').fill(nextDay(107));
      const availability = await expectAvailability;
      const data = await availability.json();
      assert.equal(availability.status(), 200);
      assert.equal(data.quote_required, true);
      assert(['confirmation_required', 'unavailable'].includes(data.availability_status));
      await page.getByText(/availability is rechecked/i).waitFor();
      await page.getByRole('link', {name: /sign in to ask agent/i}).first().waitFor();
      const guestLimit = Number(await field('guests').getAttribute('max'));
      assert.equal(guestLimit, key === 'Combined' ? 14 : 7);
      await field('guests').fill(String(guestLimit + 1));
      await form.getByRole('alert').getByText(new RegExp('allows up to ' + guestLimit)).waitFor();
      assert(await form.getByRole('button', {name:'Send request'}).isDisabled());
      await field('guests').fill('2');
      const metrics = await visual(page, label + '-' + key);
      if (key === 'G-101') await accessibility(page, label + '-' + key);
      return {selected, availability: data.availability_status, quoteRequired: true, guestLimit, ...metrics};
    });
  }
  if (label === 'desktop') {
    for (const [key, url, expected] of [
      ['signup', '/accounts/signup/', /create account/i],
      ['login', '/accounts/login/', /log in to your account/i],
      ['guest-gate', '/accounts/', /log in to your account/i],
      ['admin-gate', '/admin/', /log in/i],
      ['rules', '/property-rules/', /property rules/i],
      ['terms', '/terms/', /terms/i],
      ['privacy', '/privacy/', /privacy/i],
    ]) {
      await run(key, async () => {
        const res = await page.goto(origin + url, {waitUntil: 'domcontentloaded'});
        assert.equal(res.status(), 200);
        await page.getByText(expected).first().waitFor();
        if (key.endsWith('gate')) assert(new URL(page.url()).searchParams.has('next'));
        return {destination: new URL(page.url()).pathname};
      });
    }
    await run('auth.password-recovery-discovery', async () => {
      await ready(page, '/accounts/login/', '.modern-auth-form');
      await page.getByRole('link', {name:'Forgot password?'}).click();
      const url = new URL(page.url());
      const target = url.hash ? page.locator(url.hash) : page.getByRole('heading', {name:/reset|forgot/i});
      assert(await target.count(), 'Forgot password? only changes the fragment; no recovery form or help is rendered.');
      return {destination:url.pathname};
    });
  }
}

async function login(page, username, next = '') {
  await ready(page, '/accounts/login/' + next, '.modern-auth-form');
  const form = page.locator('.modern-auth-form');
  await form.locator('[name=username]').fill(username);
  await form.locator('[name=password]').fill(secret);
  await Promise.all([page.waitForURL(url => !url.pathname.endsWith('/login/')), form.getByRole('button', {name: 'Log in'}).click()]);
}

function serverSessionActive(sessionKey, python = process.env.MLADIS_QA_PYTHON) {
  assert(sessionKey && python, 'Expected a fixture DB session and Python runtime');
  // The session key stays on stdin; the subprocess returns only a boolean.
  const code = [
    'import sys',
    'from django.contrib.sessions.models import Session',
    'from django.utils import timezone',
    'key = sys.stdin.read().strip()',
    'print(int(Session.objects.filter(session_key=key, expire_date__gt=timezone.now()).exists()))',
  ].join('\n');
  const result = execFileSync(python, ['-c', 'import django\ndjango.setup()\n' + code], {
    input: sessionKey, encoding: 'utf8', timeout: 6000, stdio: ['pipe', 'pipe', 'ignore'],
  }).trim();
  assert.match(result, /^[01]$/);
  return result === '1';
}

async function logoutAndReturn(page, label, username, accountPath, assertAccount) {
  const evidence = {width: page.viewportSize().width};
  if (logoutOnly) {
    (report.logoutObservations ??= {})[label] = evidence;
    await login(page, username);
    await ready(page, accountPath, '.account-v2-stats');
    await assertAccount();
    evidence.protectedBefore = true;
    await visual(page, label + '-account-before-logout');
  }
  const session = logoutOnly && (await page.context().cookies(origin)).find(cookie => cookie.name === 'sessionid');
  if (logoutOnly) {
    evidence.originalSessionActive = serverSessionActive(session?.value);
    assert(evidence.originalSessionActive, 'No active fixture session before logout');
    const logoutUrl = origin + '/accounts/logout/';
    evidence.getLogoutStatus = (await page.request.get(logoutUrl, {maxRedirects:0})).status();
    evidence.missingCsrfStatus = (await page.request.post(logoutUrl, {maxRedirects:0})).status();
    evidence.sessionActiveAfterRejectedRequests = serverSessionActive(session.value);
    assert.equal(evidence.getLogoutStatus, 405, 'Logout must not accept GET');
    assert.equal(evidence.missingCsrfStatus, 403, 'Logout must require a CSRF token');
    assert(evidence.sessionActiveAfterRejectedRequests, 'Rejected requests must not log out the guest');
  }
  await ready(page, '/', '#booking form');
  const signOut = page.getByRole('button', {name:'Sign out', exact:true});
  const menu = page.getByRole('button', {name:'Expand menu'});
  if (!await signOut.isVisible() && await menu.isVisible()) {
    await menu.click();
  }
  const isLogout = request =>
    request.method() === 'POST' && request.url() === origin + '/accounts/logout/';
  const requestPromise = page.waitForRequest(isLogout, {timeout:3000}).catch(() => null);
  const responsePromise = page.waitForResponse(r => isLogout(r.request()), {timeout:3000}).catch(() => null);
  const [request, response] = await Promise.all([requestPromise, responsePromise, signOut.click()]);
  evidence.logoutPostSent = request !== null;
  evidence.logoutResponseReceived = response !== null;
  evidence.logoutStatus = response?.status() ?? null;
  const location = response && await response.headerValue('location');
  evidence.logoutRedirectPath = location ? new URL(location, origin).pathname : null;
  if (evidence.logoutRedirectPath === '/') {
    await page.waitForURL(origin + '/');
    await page.locator('#booking form').waitFor({state:'attached'});
    await page.locator('.public-nav-logout').waitFor({state:'detached'});
  }
  await visual(page, label + '-after-sign-out');
  const protectedResponse = await page.request.get(origin + accountPath, {maxRedirects:0});
  evidence.protectedHttpStatus = protectedResponse.status();
  const protectedLocation = protectedResponse.headers().location;
  evidence.protectedRedirectPath = protectedLocation ? new URL(protectedLocation, origin).pathname : null;
  const res = await page.goto(origin + accountPath);
  assert.equal(res.status(), 200);
  const final = new URL(page.url());
  evidence.revisitPath = final.pathname;
  evidence.redirectPreserved = final.searchParams.get('next') === accountPath;
  if (logoutOnly) {
    evidence.originalSessionInvalidated = !serverSessionActive(session.value);
    if (final.pathname === '/accounts/login/') await page.locator('.modern-auth-form').waitFor();
    else if (final.pathname === accountPath) await assertAccount();
    await visual(page, label + '-protected-revisit');
    // Real sign-in still must work even when the original logout checks failed.
    await page.context().clearCookies();
  }
  if (logoutOnly || final.pathname === '/accounts/login/') {
    await login(page, username, '?next=' + encodeURIComponent(accountPath));
    await assertAccount();
    evidence.reauthenticated = true;
    if (logoutOnly) await visual(page, label + '-account-reauthenticated');
  }
  const passed = evidence.logoutPostSent && evidence.logoutResponseReceived &&
    evidence.logoutStatus === 302 && evidence.logoutRedirectPath === '/' &&
    evidence.protectedHttpStatus === 302 && evidence.protectedRedirectPath === '/accounts/login/' &&
    evidence.revisitPath === '/accounts/login/' && evidence.redirectPreserved &&
    evidence.reauthenticated && (!logoutOnly || evidence.originalSessionInvalidated);
  if (logoutOnly) return {passed, evidence};
  assert(passed, 'Expected logout POST and protected-route denial: ' + JSON.stringify(evidence));
  return {...evidence, referenceRestored:true};
}

function writeLogoutManifest() {
  const sha = file => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
  const artifacts = fs.readdirSync(out).filter(name => name === 'logout.json' || name.endsWith('.png'))
    .sort().map(name => ({name, bytes:fs.statSync(path.join(out, name)).size, sha256:sha(path.join(out, name))}));
  const harness = ['site-assessment-browser.cjs', 'site-assessment-seed.py', 'run-site-assessment-fixture.sh',
    'site_assessment_settings.py'].map(name => ({name, sha256:sha(path.join(__dirname, name))}));
  const cases = report.cases.map(({key, result}) => ({key, result}));
  const manifest = {feature:'account.authentication.logout', environment:'isolated fixture',
    application:process.env.MLADIS_QA_APP_SHA, qaBase:process.env.MLADIS_QA_BASE_SHA,
    harness, cases, artifacts};
  fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
}

function mailFileCount() {
  const directory = process.env.EMAIL_FILE_PATH;
  return fs.existsSync(directory) ? fs.readdirSync(directory).length : 0;
}

async function adminSetStatus(page, id, status) {
  const url = '/admin/bookings/bookinginquiry/' + id + '/change/';
  await ready(page, url, '#id_status');
  await page.locator('#id_status').selectOption(status);
  await Promise.all([
    page.waitForURL('**/admin/bookings/bookinginquiry/'),
    page.locator('[name=_save]').click(),
  ]);
  await ready(page, url, '#id_status');
  assert.equal(await page.locator('#id_status').inputValue(), status);
}

async function journey(page, label, index) {
  const [key, slug] = stays[index];
  const username = 'qa-' + label;
  const email = username + '@example.test';
  const fixture = {label, email};
  report[label] = fixture;
  await run(label + '.signup', async () => {
    await ready(page, '/accounts/signup/', 'input[name=password1]');
    const form = page.locator('form').filter({has: page.locator('input[name=password1]')});
    for (const [name, value] of Object.entries({username, email, first_name: 'Synthetic', last_name: label, password1: secret, password2: secret})) {
      await form.locator('[name=' + name + ']').fill(value);
    }
    await Promise.all([page.waitForURL('**/accounts/'), form.getByRole('button', {name: 'Create account'}).click()]);
    return {email};
  });
  await run(label + '.payment-free-inquiry', async () => {
    await ready(page, '/stays/' + slug + '/', '#booking form');
    const form = page.locator('#booking form.public-booking-form');
    const field = name => form.locator('[name=' + name + ']');
    const checkIn = nextDay(80 + 6 * index);
    const checkOut = nextDay(82 + 6 * index);
    await field('guest_name').fill('Synthetic ' + label);
    await field('email').fill(email);
    await field('phone').fill('2025550114');
    await field('check_in').fill(checkIn);
    await field('check_out').fill(checkIn);
    await field('guests').fill('2');
    await field('message').fill('Isolated test inquiry');
    const posted = r => new URL(r.url()).pathname === '/inquiries/' && r.request().method() === 'POST';
    const submit = form.getByRole('button', {name: 'Send request'});
    const rejected = page.waitForResponse(posted);
    await submit.click();
    assert.equal((await rejected).status(), 400);
    await form.locator('.public-error-list').waitFor();
    assert.equal(await field('message').inputValue(), 'Isolated test inquiry');
    assert.equal(await field('check_out').inputValue(), checkIn);
    // Interrupt a request before it reaches Django; verify the real error UI and retry.
    await field('check_out').fill(checkOut);
    await submit.waitFor();
    await page.route('**/inquiries/', route => route.abort(), {times: 1});
    await submit.click();
    await form.getByText(/could not reach the reservation request/i).waitFor();
    assert.equal(await field('email').inputValue(), email);
    let posts = 0;
    page.on('request', r => { if (r.method() === 'POST' && new URL(r.url()).pathname === '/inquiries/') posts++; });
    const accepted = page.waitForResponse(posted);
    await submit.evaluate(button => { button.form.requestSubmit(button); button.form.requestSubmit(button); });
    const res = await accepted;
    assert.equal(res.status(), 201);
    const {inquiry} = await res.json();
    fixture.id = inquiry.id;
    fixture.reference = inquiry.request_key;
    fixture.slug = slug;
    fixture.checkIn = checkIn;
    fixture.checkOut = checkOut;
    await page.getByRole('heading', {name: 'Request received'}).waitFor();
    await page.getByText(inquiry.request_key, {exact: true}).waitFor();
    assert.equal(posts, 1);
    assert.equal(await form.count(), 0);
    await visual(page, label + '-receipt');
    return {reference: fixture.reference, product: key, invalidStatus: 400, recovered: true, immediateDuplicatePosts: posts};
  });
  if (!fixture.id) return;
  const accountPath = '/accounts/reservations/' + fixture.id + '/';
  await run(label + '.agent-setup-guidance', async () => {
    await ready(page, '/stays/' + slug + '/', '#booking form');
    const agent = page.locator('form.public-agent-prompt');
    await agent.locator('textarea').fill('Does submitting a reservation inquiry charge a payment or deposit?');
    const response = page.waitForResponse(r => new URL(r.url()).pathname === '/api/agent/' && r.request().method() === 'POST');
    await agent.getByRole('button', {name:'Ask agent'}).click();
    const actual = await response;
    assert.equal(actual.status(), 200);
    const body = await actual.json();
    assert(body.conversation_id);
    fixture.agentConversation = body.conversation_id;
    const reply = page.locator('.public-agent-reply[role=status]');
    await reply.waitFor();
    const guestText = await reply.innerText();
    await reply.screenshot({path:path.join(out, label + '-agent-setup.png')});
    assert(!/authorization (step appears next|hold)/i.test(guestText), 'Credential-free agent reply incorrectly says the inquiry is followed immediately by a deposit authorization.');
    return {replyRendered:true, providerCalled:false};
  });
  if (label === 'desktop') {
    const {c: admin, page: adminPage} = await context({width:1440,height:1000});
    try {
      await run('quote.admin-status-saved', async () => {
        await login(adminPage, 'qa-admin', '?next=/ops/reservations/');
        await adminPage.getByRole('heading', {name:'Reservations Workspace'}).waitFor();
        const search = adminPage.getByPlaceholder(/search by guest name/i);
        await search.fill(fixture.reference);
        const row = adminPage.locator('tbody tr').filter({hasText:'Synthetic desktop'});
        await row.waitFor();
        await row.click();
        await adminPage.getByRole('navigation', {name:'Reservation detail tabs'}).waitFor();
        const count = mailFileCount();
        await adminSetStatus(adminPage, fixture.id, 'quoted');
        fixture.quote = {previousMailFiles: count, afterMailFiles: mailFileCount()};
        return {adminStatus:'quoted', ...fixture.quote};
      });
      if (fixture.quote) {
        await run('quote.guest-handoff', async () => {
          await ready(page, accountPath, '.account-v2-center__actions');
          const center = page.locator('.account-v2-center');
          const text = await center.innerText();
          const quoted = /quoted/i.test(text);
          const actions = await center.getByRole('button', {name:/accept quote|continue to payment|pay now/i}).count() +
            await center.getByRole('link', {name:/accept quote|continue to payment|pay now/i}).count();
          fixture.quote.guestQuoted = quoted;
          fixture.quote.guestPayOrAcceptActions = actions;
          await visual(page, 'desktop-quoted');
          assert(quoted && actions && fixture.quote.afterMailFiles > fixture.quote.previousMailFiles, JSON.stringify(fixture.quote));
          return fixture.quote;
        });
      }
      await run('inventory.manual-confirm-and-collision', async () => {
        await adminSetStatus(adminPage, fixture.id, 'confirmed');
        await ready(page, accountPath, '.account-v2-center__actions');
        assert(/confirmed/i.test(await page.locator('.account-v2-center').innerText()));
        async function availability(slug, from, to) {
          const query = new URLSearchParams({slug, check_in: from, check_out: to, guests: '2'});
          const res = await page.request.get(origin + '/api/public/stay-availability/?' + query);
          assert.equal(res.status(), 200);
          return (await res.json()).availability_status;
        }
        const [single, other, combined] = await Promise.all(stays.map(([,stay]) => availability(stay, fixture.checkIn, fixture.checkOut)));
        const adjacent = await availability(stays[2][1], fixture.checkOut, nextDay(85));
        assert.deepEqual([single, other, combined, adjacent], ['unavailable', 'confirmation_required', 'unavailable', 'confirmation_required']);
        await visual(page, 'desktop-manually-confirmed');
        await adminSetStatus(adminPage, fixture.id, 'reviewing');
        return {single,other,combined,adjacent,stage:'manual confirmation alone; no checkout'};
      });
    } finally { await admin.close(); }
  }
  await run(label + '.reference-edit-cancel', async () => {
    await ready(page, '/accounts/', '.account-v2-center__actions');
    await page.locator('.account-v2-center').getByText('Reference: ' + fixture.reference, {exact:true}).waitFor();
    await ready(page, accountPath, '.account-v2-center__actions');
    await page.locator('.account-v2-center').getByText('Reference: ' + fixture.reference, {exact:true}).waitFor();
    await page.getByRole('link', {name: 'Edit request'}).click();
    await page.getByRole('heading', {name: 'Edit reservation request'}).waitFor();
    const form = page.locator('form').filter({has: page.getByRole('heading', {name: 'Edit reservation request'})});
    const outDate = form.locator('[name=check_out]');
    const original = await outDate.inputValue();
    await outDate.fill(await form.locator('[name=check_in]').inputValue());
    await form.getByRole('button', {name: 'Save changes'}).click();
    await form.getByText(/changes were not saved/i).waitFor();
    assert.equal(await outDate.inputValue(), await form.locator('[name=check_in]').inputValue());
    await outDate.fill(original);
    await form.locator('[name=guests]').fill('3');
    await form.getByRole('button', {name: 'Save changes'}).click();
    await page.waitForURL('**' + accountPath);
    await page.getByRole('link', {name: 'Cancel request'}).click();
    await page.locator('[name=reason]').fill('Synthetic completion');
    await page.getByRole('button', {name: 'Confirm cancellation'}).click();
    await page.waitForURL('**' + accountPath);
    await page.getByRole('status').filter({hasText: /cancel/i}).first().waitFor();
    await visual(page, label + '-canceled');
    fixture.canceled = true;
    return {edit: 'server rejected invalid date then saved valid edit', cancel: 'visible confirmation', reference: fixture.reference};
  });
  if (label === 'desktop') {
    const {c: other, page: otherPage} = await context({width:1440,height:1000});
    try {
      await run('auth.invalid-credentials-feedback', async () => {
        await ready(otherPage, '/accounts/login/', '.modern-auth-form');
        const form = otherPage.locator('.modern-auth-form');
        await form.locator('[name=username]').fill('qa-other');
        await form.locator('[name=password]').fill('Incorrect-fixture-552004');
        const denied = otherPage.waitForResponse(r => new URL(r.url()).pathname === '/accounts/login/' && r.request().method() === 'POST');
        await form.getByRole('button', {name:'Log in'}).click();
        assert.equal((await denied).status(), 200);
        assert.equal(new URL(otherPage.url()).pathname, '/accounts/login/');
        const protectedPage = await otherPage.goto(origin + accountPath);
        assert.equal(protectedPage.status(), 200);
        assert.equal(new URL(otherPage.url()).pathname, '/accounts/login/');
        await ready(otherPage, '/accounts/login/', '.modern-auth-form');
        await form.locator('[name=username]').fill('qa-other');
        await form.locator('[name=password]').fill('Incorrect-fixture-552004');
        await Promise.all([otherPage.waitForNavigation(), form.getByRole('button', {name:'Log in'}).click()]);
        await visual(otherPage, 'desktop-invalid-login');
        assert(/please enter a correct|invalid (login|credentials|password)|username and password (do not match|did not match)/i.test(await form.innerText()), 'Invalid login remains signed out but gives no visible credential error.');
        return {invalidLoginRejected:true, visibleFeedback:true};
      });
      await run('auth.other-guest-owned-route', async () => {
        await login(otherPage, 'qa-other');
        const res = await otherPage.goto(origin + accountPath);
        assert.equal(res.status(), 404);
        return {status:res.status()};
      });
      await run('auth.logout-and-return', async () => {
        return logoutAndReturn(page, label, username, accountPath, () =>
          page.locator('.account-v2-center').getByText('Reference: ' + fixture.reference, {exact:true}).waitFor());
      });
    } finally { await other.close(); }
  }
}

(async () => {
  browser = await chromium.launch(process.env.MLADIS_CHROMIUM ? {executablePath: process.env.MLADIS_CHROMIUM} : {});
  try {
    for (const [i, [label, width, height]] of widths.entries()) {
      const {c, page} = await context({width, height});
      try {
        if (live) await publicChecks(page, label);
        else if (contrastOnly) await bookingContrast(page, label);
        else if (logoutOnly) {
          const key = label + '.auth.logout-and-return';
          await run(key, async () => {
            const result = await logoutAndReturn(page, label, 'qa-logout-' + label, '/accounts/',
              () => page.getByRole('region', {name:'Account summary'})
                .getByText('qa-logout-' + label + '@example.test', {exact:true}).waitFor());
            assert(result.passed, 'Expected logout POST, session invalidation and protected-route denial');
            return result.evidence;
          });
        }
        else await journey(page, label, i);
      } finally { await c.close(); }
    }
    if (mode === 'fixture') {
      const {c, page} = await context({width:1440,height:1000});
      try {
        await run('ops.synthetic-admin', async () => {
          await login(page, 'qa-admin', '?next=/ops/reservations/');
          await page.getByRole('heading', {name: 'Reservations Workspace'}).waitFor();
          await page.locator('tbody').getByText(/synthetic desktop/i).first().waitFor();
          await visual(page, 'staff-reservations');
          const pages = [];
          for (const route of ['dashboard','calendar','properties','guests','payments','deposits','agent','maintenance','reports','workboard','settings','admin']) {
            await run('ops.route.'+route, async () => {
              const response = await page.goto(origin + '/ops/' + route + '/', {waitUntil:'domcontentloaded'});
              assert.equal(response.status(), 200);
              const expectedHeading = route === 'reports'
                ? page.getByRole('heading', {name:'Reports & Analytics'})
                : page.getByRole('heading', {level:1}).first();
              await expectedHeading.waitFor();
              const heading = await expectedHeading.innerText();
              assert(!/login|log in|loading/i.test(heading), heading);
              pages.push({route,heading});
              return {heading};
            });
          }
          await ready(page, '/admin/', 'body');
          await page.getByText(/booking platform controls|business calendar/i).first().waitFor();
          return {pages, djangoAdmin: true};
        });
      } finally { await c.close(); }
      const {c: staff, page: ops} = await context({width:834,height:1112});
      try {
        await run('ops.operator-role', async () => {
          await login(ops, 'qa-operator', '?next=/ops/reservations/');
          await ops.getByRole('heading', {name:'Reservations Workspace'}).waitFor();
          await ops.locator('tbody').getByText(/synthetic desktop/i).first().waitFor();
          await visual(ops, 'tablet-operator');
          return {speaker:'staff without superuser privileges', reservationsRead:true};
        });
      } finally { await staff.close(); }
    }
  } finally {
    fs.writeFileSync(path.join(out, mode + '.json'), JSON.stringify(report, null, 2) + '\n');
    if (logoutOnly) {
      writeLogoutManifest();
      if (report.cases.length !== widths.length || report.cases.some(c => c.result !== 'PASS') ||
          report.pageErrors.length) process.exitCode = 1;
    }
    if (contrastOnly && (report.cases.length !== widths.length * 2 ||
        report.cases.some(c => c.result !== 'PASS') || report.pageErrors.length || report.blockedWrites)) process.exitCode = 1;
    await browser.close();
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
