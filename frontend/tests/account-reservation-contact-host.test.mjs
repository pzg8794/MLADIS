import assert from 'node:assert/strict';
import test from 'node:test';
import { PublicSiteSnapshot } from '../src/domain/models.ts';

const snapshot = (email) => new PublicSiteSnapshot(
  'Synthetic QA', '', email, '', [], [], [], [], null, null, '',
);
const reference = 'MLADIS-REQ-20261209-000042';

test('builds a single-recipient URL with only a canonical reference as subject', () => {
  const url = new URL(snapshot('booking+qa@example.test').reservationContactUrl(reference));
  assert.equal(url.protocol, 'mailto:');
  assert.equal(decodeURIComponent(url.pathname), 'booking+qa@example.test');
  assert.deepEqual([...url.searchParams], [['subject', `MLADIS reservation ${reference}`]]);
  assert.equal(url.hash, '');
});

test('uses the new configuration and encodes a selected reference as data', () => {
  const alternate = reference + '?&=';
  const url = new URL(snapshot('changed@example.test').reservationContactUrl(alternate));
  assert.equal(url.pathname, 'changed@example.test');
  assert.deepEqual([...url.searchParams], [['subject', `MLADIS reservation ${alternate}`]]);
});

test('rejects missing, malformed, multi-recipient and URI-like mailboxes', () => {
  for (const email of [
    undefined, null, 123, {}, '', ' ', 'missing-domain', 'a@b', 'a@b..test', 'a@-b.test',
    'a..b@example.test', 'a@example.test\n', 'Name <a@example.test>',
    'a@example.test,b@example.test', 'a@example.test;b@example.test',
    'mailto:a@example.test', 'a@example.test?cc=b@example.test',
    'a%0d%0a@example.test', 'a@example.test#fragment',
  ]) {
    assert.equal(snapshot(email).reservationContactUrl(reference), null, JSON.stringify(email));
  }
});
