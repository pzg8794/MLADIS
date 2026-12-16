const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const ts = require('typescript');

const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'mladis-calendar-domain-'));
const cleanup = () => { if (fs.existsSync(scratch)) fs.rmSync(scratch, { recursive: true }); };
test.after(cleanup);
process.once('exit', cleanup);
for (const name of ['calendar', 'workspaceMetadata']) {
  const source = fs.readFileSync(path.resolve(`src/domain/${name}.ts`), 'utf8');
  const compiled = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 } });
  fs.writeFileSync(path.join(scratch, `${name}.js`), compiled.outputText);
}
const { CalendarWorkspace, eventCoversDay, reservationEntryUrl, calendarTodayIso } = require(path.join(scratch, 'calendar.js'));
const day = (date, status = 'available') => ({ date, day: Number(date.slice(-2)), label: date, inMonth: true, status });
const event = (id, itemId, type, start, end) => ({ id, itemId, type, start, end, title: 'Synthetic record', subtitle: '', itemName: 'Synthetic stay', guestLabel: '', rangeLabel: '', status: 'confirmed' });
const row = (id, events, days) => ({ stay: { id, name: `Synthetic G-${id}`, subtitle: '' }, events, weeks: [days], weekDays: days });
const workspace = rows => new CalendarWorkspace({ stayRows: rows });

test('sent-date earnings never allocate shared transfers to one property or guest', () => {
  const days = [day('2022-06-03')];
  const w = workspace([row(101, [], days), row(102, [], days)]);
  w.snapshot.analytics = { as_of: '2022-06-05', stays: [], reserved_blocks: [], payouts: [
    {sent: '2022-06-03', cents: 2500, items: [102]},
    {sent: '2022-06-03', cents: 4800, items: [101, 102]},
    {sent: '2022-05-30', cents: 1500, items: [102]},
  ] };
  const sum = (rows, search) => w.analyticsProjection(rows, days[0].date, 'list', days, search).payout;
  const rows = w.rowProjections();
  assert.deepEqual(sum(rows), {cents: 7300, shared: 0});
  assert.deepEqual(sum(rows.slice(1)), {cents: 2500, shared: 1});
  assert.equal(sum(rows, 'guest'), undefined);
  w.snapshot.analytics.as_of = '2022-05-29';
  assert.equal(sum(rows), undefined);
});

test('channel evidence stays out of inventory, counts only the booked listing and excludes checkout', () => {
  const days = ['01', '02', '03', '04'].map(d => day('2038-01-' + d));
  const imported = { ...event('block-1', 101, 'block', days[0].date, days[1].date), recordId: 1 };
  const open = event('block-2', 101, 'block', days[3].date, days[3].date);
  const w = workspace([row(101, [imported, open], days), row(999, [imported, open], days)]);
  w.snapshot.analytics = { reserved_blocks: [1], stays: [
    { item_id: 101, start: days[0].date, end: days[2].date, source: 'ical' },
    { item_id: 101, start: '2037-12-31', end: days[0].date, source: 'paid' },
    { item_id: 999, start: days[2].date, end: days[3].date, source: 'paid' },
  ] };
  const report = rows => w.analyticsProjection(rows, days[0].date, 'month', days);
  const data = report(w.rowProjections());
  assert.deepEqual(data.sources, { paid: 1, ical: 1, direct: 0 });
  assert.deepEqual(data.recordMix, { reservations: 2, blocks: 1, prices: 0 });
  assert.deepEqual(data.dailyCounts.map(d => d.count), [1, 1, 1, 0]);
  assert.deepEqual(data.arrivals, [['2038-01', 2], ['2037-12', 1]]);
  assert.equal(report(w.visibleRows({activeStayFilters: [999]})).recordMix.reservations, 1);
  assert.equal(data.topGuests.length, 0);
  assert.equal(w.reservationCount(), 0);
});

test('calendar navigation retains multiple stays, period and weekends without carrying a guest search', () => {
  const { calendarFilters, calendarQuery } = require(path.join(scratch, 'calendar.js'));
  const params = new URLSearchParams('item=101&item=102&item=101&item=bad&search=private');
  const query = calendarQuery('2038-01-02', 'week', calendarFilters(params), false);
  assert.equal(query, 'date=2038-01-02&view=week&item=101&item=102&weekends=0');
  assert.deepEqual([...calendarFilters(new URLSearchParams(query))], [101, 102]);
  assert.deepEqual([...calendarFilters(new URLSearchParams('item=0'))], ['all']);
});

test('hidden weekends apply to all monthly projections, but never erase the explicit Day view', () => {
  const dates = ['2038-01-01', '2038-01-02', '2038-01-03', '2038-01-04'].map(x => day(x));
  const w = workspace([row(101, [event('block-1', 101, 'block', '2038-01-02', '2038-01-03')], dates)]);
  const focus = dates[1].date;
  const weekdays = w.periodDays('month', focus, false);
  assert.equal(weekdays.length, 2);
  const args = [w.rowProjections(), 'month', focus, weekdays];
  assert.equal(w.listProjection(...args).filteredEvents.length, 0);
  assert.equal(w.roomsProjection(...args).blocks.length, 0);
  assert.equal(w.analyticsProjection(args[0], focus, 'month', weekdays).periodEvents.length, 0);
  assert.deepEqual(w.periodDays('list', focus, false), [dates[1]]);
  assert.equal(w.selectionFromCells(args[0], 'list', focus, false, { rowIndex: 0, colIndex: 0 }, { rowIndex: 0, colIndex: 0 }).dates[0].date, focus);
});

test('Update calendars pulls each connected feed once and continues after a failed stay', async () => {
  const source = fs.readFileSync(path.resolve('src/application/CalendarWorkspaceService.ts'), 'utf8');
  const compiled = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 } });
  fs.writeFileSync(path.join(scratch, 'service.js'), compiled.outputText);
  const { CalendarWorkspaceService } = require(path.join(scratch, 'service.js'));
  const calls = [];
  const service = new CalendarWorkspaceService({ importAirbnb: async (id, link) => {
    calls.push([id, link]);
    if (id === 101) throw Error('offline');
    return { count: 2 };
  } });
  const results = await service.updateCalendars([101, 102, 101, 999].map(id => ({ id, isConfigured: id !== 999 })));
  assert.deepEqual(calls, [[101, ''], [102, '']]);
  assert.match(results.get(101), /not confirmed/);
  assert.match(results.get(102), /Updated: 2/);
  assert.equal(results.size, 2);
});

test('reservation checkout is exclusive; blocks and nightly overrides include the last night', () => {
  for (const type of ['reservation', 'block', 'price']) {
    const record = event('record', 101, type, '2038-12-30', '2039-01-01');
    assert.equal(eventCoversDay(record, '2038-12-30'), true);
    assert.equal(eventCoversDay(record, '2039-01-01'), type !== 'reservation');
    assert.equal(eventCoversDay(record, '2039-01-02'), false);
  }
});

test('a selected combined row retains inventory-impacting single-unit records', () => {
  const booking = event('reservation-1', 101, 'reservation', '2038-01-01', '2038-01-03');
  const w = workspace([row(101, [booking], [day('2038-01-01', 'booked')]), row(999, [booking], [day('2038-01-01', 'booked')])]);
  assert.equal(w.filteredEvents({ activeStayFilters: [999] }).length, 1);
  assert.equal(w.filteredEvents({ activeStayFilters: [999], search: 'nonmatching' }).length, 0);
  assert.equal(w.snapshot.stayRows[1].weekDays[0].status, 'booked');
});

test('shared inventory projections never double-count the same reservation', () => {
  const booking = event('reservation-1', 101, 'reservation', '2038-01-01', '2038-01-03');
  const w = workspace([row(101, [booking], [day('2038-01-01')]), row(999, [booking], [day('2038-01-01')])]);
  assert.equal(w.reservationCount(), 1);
  const projection = w.analyticsProjection(w.rowProjections(), '2038-01-01', 'month', []);
  assert.equal(projection.stayCounts.find(x => x.id === 101).count, 1);
  assert.equal(projection.stayCounts.find(x => x.id === 999).count, 0);
});

test('occupancy measures distinct blocked nights rather than number of records', () => {
  const days = ['01', '02', '03', '04'].map(d => day(`2038-01-${d}`));
  const records = [event('r1', 101, 'reservation', '2038-01-01', '2038-01-04'), event('b1', 101, 'block', '2038-01-02', '2038-01-02')];
  const w = workspace([row(101, records, days)]);
  assert.equal(w.roomsProjection(w.rowProjections(), 'month', '2038-01-01', days).rowSummaries[0].occupiedPercent, 75);
});

test('nightly pricing does not make a stay unavailable or create hourly inventory', () => {
  const w = workspace([row(101, [event('p1', 101, 'price', '2038-01-01', '2038-01-01')], [day('2038-01-01')])]);
  const schedule = w.roomsProjection(w.rowProjections(), 'month', '2038-01-01', []).scheduleSlots;
  assert.equal(schedule.length, 1);
  assert.equal(schedule[0].slot, '2038-01-01');
  assert.equal(schedule[0].isAvailable, true);
});

test('reservation handoff uses exact property and checkout after the final selected night', () => {
  const url = new URL(reservationEntryUrl(101, { start: '2038-12-30', end: '2038-12-31' }), 'https://example.test');
  assert.equal(url.pathname, '/ops/reservations/new/');
  assert.equal(url.searchParams.get('item'), '101');
  assert.equal(url.searchParams.get('check_in'), '2038-12-30');
  assert.equal(url.searchParams.get('check_out'), '2039-01-01');
  assert.deepEqual([...url.searchParams.keys()], ['item', 'check_in', 'check_out']);
});

test('reversed selection is normalized before reservation handoff', () => {
  const params = new URL(reservationEntryUrl(102, { start: '2038-02-03', end: '2038-02-01' }), 'https://example.test').searchParams;
  assert.equal(params.get('check_in'), '2038-02-01');
  assert.equal(params.get('check_out'), '2038-02-04');
});

test('calendar uses local civil date rather than UTC date near midnight', () => {
  const oldZone = process.env.TZ, RealDate = Date;
  process.env.TZ = 'America/New_York';
  global.Date = class extends RealDate { constructor(...args) { super(...(args.length ? args : ['2026-12-16T01:00:00Z'])); } };
  try { assert.equal(calendarTodayIso(), '2026-12-15'); }
  finally { global.Date = RealDate; if (oldZone === undefined) delete process.env.TZ; else process.env.TZ = oldZone; }
});

test('weekend filtering keeps header and selection dates aligned', () => {
  const days = ['2038-01-01', '2038-01-02', '2038-01-03', '2038-01-04'].map(x => day(x));
  const w = workspace([row(101, [], days)]);
  const visible = w.periodDays('week', '2038-01-01', false);
  const selection = w.selectionFromCells(w.rowProjections(), 'week', '2038-01-01', false, { rowIndex: 0, colIndex: 0 }, { rowIndex: 0, colIndex: visible.length - 1 });
  assert.deepEqual(selection.dates, visible);
});

test('room status comes from the selected room, not the first row', () => {
  const booking = event('reservation-2', 102, 'reservation', '2038-01-01', '2038-01-03');
  const w = workspace([row(101, [], [day('2038-01-01')]), row(102, [booking], [day('2038-01-01', 'booked')])]);
  assert.equal(w.roomsProjection(w.rowProjections(), 'week', '2038-01-01', [day('2038-01-01')], '', 102).scheduleSlots[0].isAvailable, false);
});

test('list property filter retains component bookings affecting combined inventory', () => {
  const booking = event('reservation-1', 101, 'reservation', '2038-01-01', '2038-01-03');
  const w = workspace([row(101, [booking], [day('2038-01-01', 'booked')]), row(999, [booking], [day('2038-01-01', 'booked')])]);
  const projection = w.listProjection(w.rowProjections(), 'week', '2038-01-01', [day('2038-01-01')], { stayFilter: 999 });
  assert.equal(projection.filteredEvents.length, 1);
  assert.equal(projection.filteredEvents[0].itemId, 101);
});

test('Today filter does not include a reservation checking out today', () => {
  const today = calendarTodayIso();
  const booking = event('reservation-past', 101, 'reservation', '2000-01-01', today);
  const w = workspace([row(101, [booking], [day('2000-01-01'), day(today)])]);
  const projection = w.listProjection(w.rowProjections(), 'month', today, [], { timeFilter: 'today' });
  assert.equal(projection.filteredEvents.length, 0);
});
