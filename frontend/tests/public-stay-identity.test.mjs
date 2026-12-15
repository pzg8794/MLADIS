import assert from 'node:assert/strict';
import test from 'node:test';
import { PublicSiteSnapshot, PublicStay, AgentAccessStatus } from '../src/domain/models.ts';

const stay = (id, rating = '4.70', count = 12) => new PublicStay(
  id, `Synthetic property ${id}`, `synthetic-${id}`, '', '', '', '/synthetic.jpg',
  rating, count, {}, '', [], `/stays/synthetic-${id}/`, '', 7, [], [], [],
);

test('featured and comparison views reuse the exact existing PublicStay instances', () => {
  const first = stay(1);
  const second = stay(2);
  const agent = new AgentAccessStatus(false, 5, 0, 5, false, '/accounts/login/');
  const snapshot = new PublicSiteSnapshot('Synthetic QA', '', '', '', [first, second], [], [], [], null, agent, '', 'api', 2);
  assert.strictEqual(snapshot.homepageFeaturedStay, second);
  assert.strictEqual(snapshot.homepageComparisonStays[0], second);
  assert.strictEqual(snapshot.homepageComparisonStays[1], first);
  assert.strictEqual(snapshot.stays[1], snapshot.homepageFeaturedStay);
});

test('the property model owns rating validity and never invents missing scores', () => {
  assert.equal(stay(1, '4.93', 42).hasGuestRating, true);
  assert.equal(stay(1, '5.00', 1).hasGuestRating, true);
  for (const [rating, count] of [['', 12], ['0', 12], ['5.01', 12], ['NaN', 12], ['4.93', 0], ['4.93', null], ['4.93', 1.5]]) {
    assert.equal(stay(1, rating, count).hasGuestRating, false);
  }
});
