// Read-only release acceptance for completed public functionality.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';

const [local, production] = process.argv.slice(2);
assert(local && production, 'Usage: node public-critical-smoke.mjs <local-origin> <production-origin>');
const headers = { DNT: '1', 'Sec-GPC': '1', Cookie: 'mladis_analytics_consent=denied' };
const sha = body => createHash('sha256').update(body).digest('hex');
const fetchAt = async (origin, path, status = 200) => {
  const response = await fetch(new URL(path, origin), { headers, redirect: 'manual' });
  assert.equal(response.status, status, path);
  return response;
};

async function audit(origin) {
  assert.equal(await (await fetchAt(origin, '/healthz')).text(), 'ok');
  const shell = await (await fetchAt(origin, '/')).text();
  const appJs = shell.match(/src="([^"]*\/assets\/app(?:\.[a-f0-9]+)?\.js\?v=[^"]+)"/)?.[1];
  const appCss = shell.match(/href="([^"]*\/assets\/app(?:\.[a-f0-9]+)?\.css\?v=[^"]+)"/)?.[1];
  assert(appJs && appCss, 'Django release assets');
  const site = await (await fetchAt(origin, '/api/site/summary/')).json();
  const reservations = await (await fetchAt(origin, '/api/account/summary/')).json();
  assert.equal(site.agent.is_authenticated, false);
  assert.equal(site.agent.can_ask, false);
  assert.equal(reservations.authenticated, false);
  assert(!('reservations' in reservations), 'Anonymous response contains reservation data');
  assert(site.stays.length > 0, 'No readable stays');
  for (const stay of site.stays) {
    assert(stay.rules.length > 0, 'Missing published rules for ' + stay.slug);
    assert(stay.rules.every(rule => rule.title && rule.description), 'Incomplete published rule');
    await fetchAt(origin, new URL(stay.detail_url).pathname);
  }
  await fetchAt(origin, '/accounts/login/');
  for (const path of ['/accounts/', '/accounts/reservations/90609001/', '/accounts/reservations/90609001/edit/', '/accounts/reservations/90609001/cancel/', '/ops/dashboard/']) {
    const challenge = await fetchAt(origin, path, 302);
    assert(new URL(challenge.headers.get('location'), origin).pathname.startsWith('/accounts/login/'));
  }
  const js = await (await fetchAt(origin, appJs)).text();
  const css = await (await fetchAt(origin, appCss)).text();
  return {
    revisionKey: new URL(appJs, origin).searchParams.get('v'),
    js: sha(js),
    css: sha(css.replace(/url\("?\/static\/frontend\/modern-dashboard\/stays\/stay-6br(?:\.[a-f0-9]+)?\.jpg"?\)/g,
      'url(/static/frontend/modern-dashboard/stays/stay-6br.jpg)')),
    stays: site.stays.map(stay => ({ slug: stay.slug, ruleCount: stay.rules.length })),
    anonymousProtection: 'PASS',
    signedInAgentAndProviders: 'NOT_TESTED',
  };
}

const a = await audit(local), b = await audit(production);
assert.equal(a.revisionKey, b.revisionKey, 'Release cache marker mismatch');
assert.equal(a.js, b.js, 'Served JavaScript mismatch');
assert.equal(a.css, b.css, 'Served CSS mismatch after collected URL normalization');
assert.deepEqual(a.stays, b.stays, 'Published stay/rule coverage differs');
console.log(JSON.stringify({ local: a, production: b, parity: 'PASS' }, null, 2));
