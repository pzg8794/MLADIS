import assert from 'node:assert/strict';
import test from 'node:test';
import { OpsReservation, ReservationMoney, ReservationPaymentPlan, ReservationMoney as Money,
  reservationPageNumbers, reservationsCsv, reservationOptions, filterReservations, reservationStatusCounts,
} from '../src/domain/reservations.ts';

test('an authorization is not a captured payment and unknown money stays unknown', () => {
  const amount = new Money(10000, 'USD', '$100');
  const plan = status => new ReservationPaymentPlan(amount, amount, amount, status, []);
  assert.equal(plan('requires_capture').label, 'Authorized');
  assert.equal(plan('requires_capture').tone, 'hold');
  assert.equal(plan('captured').label, 'Paid');
  assert.equal(plan('not_recorded').label, 'Not recorded');
  assert.equal(new ReservationMoney(null, 'USD', 'Not recorded').withCurrencySuffix(), 'Not recorded');
});

test('pagination includes the actual middle page and both boundaries', () => {
  assert.deepEqual(reservationPageNumbers(5, 12), [1, 4, 5, 6, 12]);
  assert.deepEqual(reservationPageNumbers(1, 1), [1]);
  assert.deepEqual(reservationPageNumbers(12, 12), [1, 11, 12]);
});

test('active holds remain discoverable independently of booking status', () => {
  const reservation = { statusFilter: 'confirmed', depositHold: { status: 'requires_capture' }, paymentPlan: { status: 'not_recorded' } };
  reservation.matchesStatus = status => OpsReservation.prototype.matchesStatus.call(reservation, status);
  assert.equal(reservation.matchesStatus('hold'), true);
  assert.equal(reservation.matchesStatus('confirmed'), true);
  assert.equal(reservationStatusCounts([reservation]).hold, 1);
  reservation.depositHold.status = 'captured';
  assert.equal(reservation.matchesStatus('hold'), false);
});

const synthetic = (index, name = `Synthetic ${index}`) => ({
  requestKey: `QA-${index}`, channel: 'Direct Website', listing: `Stay ${index}`,
  guest: { name, email: 'synthetic@example.test', phone: '', country: 'Not recorded' },
  stay: { name: `Stay ${index}` }, dates: { checkIn: '2032-01-02', checkOut: '2032-01-04' },
  guestsLabel: '2', status: { label: 'New' }, risk: { label: 'Low Risk' },
  paymentPlan: { label: 'Not recorded', total: new Money(null, 'USD', 'Not recorded') },
  depositHold: { label: 'Not requested' }, matchesSearch: query => name.includes(query),
  matchesStatus: status => status === 'all' || status === 'pending',
});

test('listing choices are not arbitrarily truncated and filters compose', () => {
  const rows = Array.from({ length: 12 }, (_, index) => synthetic(index));
  assert.equal(reservationOptions(rows).listings.length, 13);
  assert.equal(filterReservations(rows, { search: '11', status: 'pending', listing: 'Stay 11',
    channel: 'Direct Website', country: 'Not recorded', risk: 'All levels' }).length, 1);
});

test('export serializes exactly its input, escaping quotes and spreadsheet formulas', () => {
  const csv = reservationsCsv([synthetic(1, '=2+2'), synthetic(2, 'Synthetic, "quoted"')]);
  assert(csv.includes('"\'=2+2"'));
  assert(csv.includes('"Synthetic, ""quoted"""'));
  assert(csv.includes('Not recorded'));
  assert(!csv.includes('QA-3'));
});
