const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

// Run against two disposable Django fixtures, never the canonical runtimes.
const { chromium } = require(process.env.QA_PLAYWRIGHT || 'playwright');
const { before, after } = JSON.parse(process.argv[2]);
for (const url of [before, after]) assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);
const out = process.argv[3];
const evidence = [];
const metrics = '.public-home-metrics--strip > .public-home-loved-card';
const spotlight = '#booking .public-booking__form-stack > .public-guest-spotlight';
const routes = [
  '/stays/mladis-santo-domingo-guest-home/',
  '/stays/mladis-three-bedroom-vacation-home/',
  '/stays/mladis-santo-domingo-vacation-home/',
];
const viewport = width => ({ width, height: width === 390 ? 950 : 1024 });
const assets = ['js', 'css'];
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const guests = JSON.parse(process.env.QA_RATINGS || '[["4.91",31],["4.82",24],["4.73",18]]');

async function fixture(browser, origin, width, language, options = {}) {
  const context = await browser.newContext({
    viewport: viewport(width), locale: language === 'es' ? 'es-DO' : 'en-US',
    reducedMotion: options.reducedMotion || 'no-preference', deviceScaleFactor: 1, serviceWorkers: 'block',
    extraHTTPHeaders: { DNT: '1', 'Sec-GPC': '1' },
  });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.route('**/*', async route => {
    const r = route.request();
    if (!r.url().startsWith(origin + '/')) return ['image', 'font'].includes(r.resourceType()) ? route.continue() : route.abort();
    if (!['GET', 'HEAD'].includes(r.method()) && !(options.inquiry && new URL(r.url()).pathname === '/inquiries/')) {
      return route.abort();
    }
    if (options.valid !== undefined && new URL(r.url()).pathname === '/api/site/summary/') {
      const response = await route.fetch();
      const json = await response.json();
      assert.equal(json.stays.length, 3);
      for (const stay of json.stays.slice(options.valid)) {
        Object.assign(stay, { rating: '', review_count: null, rating_breakdown: {} });
      }
      return route.fulfill({ response, json });
    }
    return route.continue();
  });
  await context.addInitScript(lang => {
    if (window === window.top && location.hostname === '127.0.0.1') localStorage.setItem('mladis_language', lang);
  }, language);
  if (options.clock) {
    const time = Date.now();
    await page.clock.install({ time });
    await page.clock.pauseAt(time + 1000);
  }
  async function open(route) {
    const served = Object.fromEntries(await Promise.all([
      ...assets.map(async kind => {
        const response = await page.waitForResponse(r => new URL(r.url()).pathname.endsWith('/assets/app.' + kind));
        assert.equal(response.status(), 200);
        return [kind, hash(await response.body())];
      }),
      page.goto(origin + route, { waitUntil: 'domcontentloaded' }).then(r => ['status', r.status()]),
    ]));
    assert.equal(served.status, 200);
    await page.locator('main.public-site').waitFor();
    await page.locator('#booking .public-booking__form-stack form').waitFor();
    const consent = page.getByRole('button', { name: language === 'es' ? 'Solo lo necesario' : 'Necessary only', exact: true });
    if (await consent.count()) await consent.click();
    const agent = page.locator('#booking .public-agent-card a.public-agent-action');
    await agent.waitFor();
    const signIn = new URL(await agent.getAttribute('href'), origin);
    assert.equal(signIn.pathname, '/accounts/login/');
    assert.equal(signIn.searchParams.get('next'), route + '#booking');
    return served;
  }
  async function close() {
    try { assert.deepEqual(errors, []); } finally { await context.close(); }
  }
  return { page, open, close };
}

async function value(card, language) {
  const name = await card.locator('.public-rotating-rating__stay').innerText();
  const score = (await card.locator('.public-rating-highlight__score').innerText()).replace(',', '.');
  const caption = await card.locator('.public-rating-highlight__attribution').innerText();
  assert.match(caption, language === 'es' ? /rese.as? en Airbnb/ : /Airbnb reviews?/);
  const count = Number(caption.match(/^\d+/)[0]);
  const index = guests.findIndex(([scoreValue, countValue]) => scoreValue === score && countValue === count);
  assert(index >= 0, `Unexpected synthetic score/count: ${score}/${count}`);
  assert.equal(await card.locator('.public-home-v5-stars svg').count(), 5);
  assert(await card.locator('.public-rating-highlight__summary').innerText());
  assert(!(await card.locator('img').getAttribute('src')).includes('pravatar'));
  assert.match(name, [/G-101/, /G-102/, /Vacation Home|vacaciones|G-101.*G-102/i][index]);
  return { name, score, count, index };
}

async function positions(page, width, present, route) {
  const bounds = await page.evaluate(({ metrics, spotlight }) => {
    const el = s => document.querySelector(s);
    const result = rect => rect ? { x: rect.x, y: rect.y, right: rect.right, bottom: rect.bottom } : null;
    const rect = s => result(el(s)?.getBoundingClientRect());
    const strip = el('.public-home-metrics--strip');
    return {
      metrics: rect(metrics), strip: rect('.public-home-metrics--strip'),
      third: rect('.public-home-metrics--strip > .public-home-metric:nth-child(4)'),
      afterThree: !!el(metrics)?.matches(':nth-child(5)') && strip?.children.length === 5,
      spotlight: rect(spotlight), agent: rect('#booking .public-agent-card'),
      form: rect('#booking .public-booking__form-stack form'), spotlightFirst: !!el(spotlight)?.matches(':first-child'),
      anchor: !!el('#booking-request-form'), pageWidth: document.documentElement.scrollWidth,
    };
  }, { metrics, spotlight });
  assert(bounds.anchor && bounds.form && bounds.agent);
  assert(bounds.pageWidth <= width + 1, `overflow: ${bounds.pageWidth} > ${width}`);
  assert.equal(!!bounds.spotlight, present);
  if (route === '/') {
    assert.equal(!!bounds.metrics, present);
    if (present) {
      assert(bounds.afterThree);
      assert(Math.abs(bounds.metrics.right - bounds.strip.right) < 2);
      if (width === 1440) assert(bounds.metrics.x >= bounds.third.right && Math.abs(bounds.third.y - bounds.metrics.y) < 2);
      else assert(bounds.metrics.y >= bounds.third.bottom);
    }
  }
  if (present) {
    assert(bounds.spotlightFirst && bounds.spotlight.bottom <= bounds.form.y + 1);
    if (width === 1440) assert(bounds.spotlight.x >= bounds.agent.right);
    else assert(bounds.spotlight.y >= bounds.agent.bottom);
  }
  return bounds;
}

async function photos(page) {
  const images = page.locator('.public-hero img, .public-stay-card img, .public-stay-detail-hero img');
  for (const image of await images.all()) {
    await image.scrollIntoViewIfNeeded();
    await image.evaluate(e => e.decode());
  }
  await page.evaluate(() => window.scrollTo(0, 0));
}

async function visual(browser, origin, phase, width, language) {
  const f = await fixture(browser, origin, width, language);
  try {
    const served = await f.open('/');
    const bounds = await positions(f.page, width, phase === 'after', '/');
    if (phase === 'after') for (const s of [metrics, spotlight]) await value(f.page.locator(s), language);
    await photos(f.page);
    const prefix = path.join(out, `${phase}-${width}-${language}`);
    if (language === 'en') {
      await f.page.screenshot({ path: prefix + '-full.png', fullPage: true, animations: 'disabled' });
      await f.page.locator('#booking').screenshot({ path: prefix + '-booking.png' });
    }
    evidence.push({ phase, width, language, route: '/', utc: new Date().toISOString(), served, bounds });
  } finally { await f.close(); }
}

async function timed(browser, width, language) {
  const f = await fixture(browser, after, width, language, { clock: true });
  try {
    const served = await f.open('/');
    await f.page.mouse.move(1, 1);
    const pair = () => Promise.all([metrics, spotlight].map(s => value(f.page.locator(s), language)));
    const start = await pair();
    const frames = [];
    const take = async ms => {
      const values = await pair();
      assert.deepEqual(values[0], values[1]);
      assert.equal(new URL(f.page.url()).pathname, '/');
      frames.push({ ms, utc: new Date().toISOString(), values });
      if (width === 390 && language === 'en' && ms !== 4999) {
        for (const [i, s] of [metrics, spotlight].entries()) {
          await f.page.locator(s).screenshot({ path: path.join(out, `timed-${ms}-${i}.png`) });
        }
      }
    };
    // The browser clock was paused before mount, so both effects start at the same instant.
    await take(0);
    await f.page.clock.runFor(4999); await take(4999);
    assert.deepEqual(frames[1].values, frames[0].values);
    await f.page.clock.runFor(1); await take(5000);
    await f.page.clock.runFor(5000); await take(10000);
    await f.page.clock.runFor(5000); await take(15000);
    assert.equal(new Set([frames[0], ...frames.slice(2, 4)].map(x => x.values[0].index)).size, 3);
    assert.deepEqual(frames.at(-1).values, start);
    evidence.push({ case: 'timed exact Chromium clock', width, language, route: '/', served, frames });
  } finally { await f.close(); }
}

async function realTime(browser) {
  const f = await fixture(browser, after, 390, 'en');
  try {
    await f.open('/');
    const sequence = [];
    const start = Date.now();
    for (const target of [0, 5400, 10400, 15400]) {
      await new Promise(resolve => setTimeout(resolve, Math.max(0, start + target - Date.now())));
      const values = await Promise.all([metrics, spotlight].map(s => value(f.page.locator(s), 'en')));
      sequence.push({ elapsed: Date.now() - start, values, utc: new Date().toISOString() });
    }
    for (const index of [0, 1]) {
      assert.equal(new Set(sequence.slice(0, 3).map(frame => frame.values[index].index)).size, 3);
      assert.deepEqual(sequence[0].values[index], sequence[3].values[index]);
    }
    evidence.push({ case: 'real-time mobile wraparound', width: 390, language: 'en', route: '/', sequence });
  } finally { await f.close(); }
}

async function edgeCases(browser) {
  for (const valid of [0, 1, 2]) {
    const f = await fixture(browser, after, 390, 'en', { valid, clock: true, reducedMotion: 'reduce' });
    try {
      await f.open('/');
      for (const s of [metrics, spotlight]) {
        const card = f.page.locator(s);
        assert.equal(await card.count(), valid ? 1 : 0);
        if (valid === 0) continue;
        const initial = await value(card, 'en');
        assert.equal(await card.getByRole('button').count(), valid === 2 ? 3 : 0);
        await f.page.clock.fastForward(10000);
        assert.deepEqual(await value(card, 'en'), initial);
        if (valid === 2) {
          const next = card.getByRole('button', { name: 'Next rating' });
          await next.focus();
          await f.page.keyboard.press('Enter');
          assert.notDeepEqual(await value(card, 'en'), initial);
          assert(await next.evaluate(e => e === document.activeElement));
          await f.page.keyboard.press('Enter');
          assert.deepEqual(await value(card, 'en'), initial);
          await card.getByRole('button', { name: 'Previous rating' }).press('Enter');
          assert.notDeepEqual(await value(card, 'en'), initial);
          await card.getByRole('button', { name: 'Resume ratings' }).press('Enter');
          await f.page.clock.runFor(5000);
          assert.deepEqual(await value(card, 'en'), initial);
          await card.getByRole('button', { name: 'Pause ratings' }).press('Enter');
          await f.page.clock.runFor(10000);
          assert.deepEqual(await value(card, 'en'), initial);
        }
      }
      assert.equal(await f.page.locator('#booking .public-booking__form-stack form').count(), 1);
      evidence.push({ case: 'missing ratings and reduced motion/keyboard', valid });
    } finally { await f.close(); }
  }
}

async function detailAndInquiry(browser, width, language, route, submit = false) {
  const f = await fixture(browser, after, width, language, { inquiry: submit });
  try {
    const served = await f.open(route);
    const page = f.page;
    await positions(page, width, true, route);
    const rating = await value(page.locator(spotlight), language);
    assert.equal(rating.index, routes.indexOf(route));
    assert.equal(await page.locator(spotlight).getByRole('button').count(), 0);
    assert.equal(await page.locator(spotlight + ' img').count(), 1);
    const categories = page.locator('.public-rating-breakdown');
    assert(await categories.count());
    if (submit) {
      const form = page.locator('#booking .public-booking__form-stack form');
      const date = (days) => new Date(Date.now() + days * 86400000).toISOString().slice(0, 10);
      await form.locator('[name=guest_name]').fill('Synthetic Ratings QA');
      await form.locator('[name=email]').fill('ratings-fixture@example.test');
      await form.locator('[name=check_in]').fill(date(65));
      const quote = page.waitForResponse(r => new URL(r.url()).pathname === '/api/public/stay-availability/');
      await form.locator('[name=check_out]').fill(date(68));
      const avail = await quote;
      assert.equal(avail.status(), 200);
      assert.equal((await avail.json()).ok, true);
      await form.getByText(/MLADIS must confirm against/).waitFor();
      assert(await form.getByText(/No payment or deposit is collected/).isVisible());
      const receipt = page.waitForResponse(r => new URL(r.url()).pathname === '/inquiries/' && r.request().method() === 'POST');
      await form.locator('[type=submit]').click();
      const reply = await receipt;
      const data = await reply.json();
      assert(reply.ok() && data.ok && data.inquiry?.request_key, JSON.stringify(data));
      await page.locator('.public-booking-form .public-success strong').waitFor();
      assert.equal(await page.locator('.public-booking-form .public-success strong').innerText(), data.inquiry.request_key);
      assert.deepEqual(await value(page.locator(spotlight), language), rating);
      assert.equal(await page.locator('.public-deposit-modal').count(), 0);
    }
    evidence.push({ case: 'listing detail and inquiry readiness', width, language, route, submit, served });
  } finally { await f.close(); }
}

async function main() {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.QA_CHROME });
  const widths = [1440, 834, 390];
  const tasks = widths.flatMap(width => ['en', 'es'].flatMap(language => [
    () => visual(browser, after, 'after', width, language),
    ...(language === 'en' && process.env.QA_SKIP_BEFORE !== '1' ? [() => visual(browser, before, 'before', width, language)] : []),
    ...routes.map(route => () => detailAndInquiry(browser, width, language, route,
      process.env.QA_READ_ONLY !== '1' && width === 390 && language === 'en' && route === routes[0])),
  ]));
  tasks.push(...[1440, 834, 390].map(width => () => timed(browser, width, 'en')));
  tasks.push(() => timed(browser, 390, 'es'), () => edgeCases(browser), () => realTime(browser));
  try {
    for (let i = 0; i < tasks.length; i += 4) {
      const results = await Promise.allSettled(tasks.slice(i, i + 4).map(run => run()));
      for (const result of results) if (result.status === 'rejected') throw result.reason;
      console.log(`PASS ${Math.min(i + 4, tasks.length)}/${tasks.length}`);
    }
    fs.writeFileSync(path.join(out, 'observations.json'), JSON.stringify({ browser: browser.version(), evidence }, null, 2) + '\n');
  } finally { await browser.close(); }
}

main().catch(e => { console.error(e); process.exitCode = 1; });
