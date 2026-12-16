const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const postcss = require('postcss');

test('list records and analytics are keyboard-accessible scroll regions', () => {
  const views = fs.readFileSync('src/ui/pages/calendar/CalendarWorkspaceViews.tsx', 'utf8');
  for (const label of ['Calendar records', 'Calendar analytics']) {
    assert(views.includes(`aria-label="${label}" tabIndex={0}`));
  }
  const css = postcss.parse(fs.readFileSync('src/styles.css', 'utf8'));
  const panels = new Set();
  css.walkRules(rule => {
    if (rule.nodes.some(d => d.prop === 'overflow' && d.value === 'auto') &&
        rule.nodes.some(d => d.prop === 'min-height' && d.value === '0')) {
      rule.selectors.forEach(selector => panels.add(selector));
    }
  });
  for (const panel of ['.calendar-list-body', '.calendar-analytics-view', '.calendar-rooms-view']) {
    assert(panels.has(panel), panel);
  }
});

test('Rooms keeps the Nights heading outside a focusable, bounded scroll region', () => {
  const view = fs.readFileSync('src/ui/pages/calendar/CalendarWorkspaceViews.tsx', 'utf8');
  const list = view.indexOf('id="calendar-nights" role="region"');
  assert(view.indexOf('id="calendar-nights-title"') >= 0 && list > view.indexOf('id="calendar-nights-title"'));
  assert(list < view.indexOf('scheduleSlots.map'));
  assert.match(view, /aria-labelledby="calendar-nights-title" tabIndex=\{0\}/);
  const css = postcss.parse(fs.readFileSync('src/styles.css', 'utf8'));
  const styles = {};
  css.walkRules('.calendar-nights-scroll', rule => rule.walkDecls(d => { styles[d.prop] = d.value; }));
  assert.equal(styles['overflow-y'], 'auto');
  assert.equal(styles['overscroll-behavior-y'], 'contain');
  assert.match(styles['max-height'], /dvh/);
});

test('Rooms adapts stay navigation and night rows to their individual pane widths', () => {
  const css = postcss.parse(fs.readFileSync('src/styles.css', 'utf8'));
  const containers = new Set();
  css.walkAtRules('container', query => {
    query.walkRules(rule => {
      if (rule.selector.endsWith('.calendar-rooms-view') || rule.selector === '.calendar-nights-rows article') {
        containers.add(query.params.split(' ')[0]);
      }
    });
  });
  assert.deepEqual(containers, new Set(['calendar', 'room']));
});

test('both property rows replace selection; only the drawer toggles multiple stays', () => {
  const page = fs.readFileSync('src/ui/pages/OpsCalendarPage.tsx', 'utf8');
  assert.equal(page.split('onClick={() => chooseFilter(row.stay.id)}').length - 1, 2);
  assert.equal(page.split('aria-pressed={activeStayFilters.has(row.stay.id)}').length - 1, 2);
  assert.equal(page.split('onClick={() => toggleStayFilter(row.stay.id)}').length - 1, 1);
});

test('all record mix chart paints use data boundaries rather than fixed shares', () => {
  const css = postcss.parse(fs.readFileSync('src/styles.css', 'utf8'));
  const paints = [];
  css.walkRules(rule => {
    if (rule.selector.endsWith('.calendar-donut')) {
      rule.walkDecls(/^background/, declaration => paints.push(declaration.value));
    }
  });
  assert(paints.length);
  for (const paint of paints) {
    for (const stop of ['--reservation-end', '--block-end', '--mix-rest']) assert(paint.includes(stop));
  }
});

test('analytics columns follow the visible period at every breakpoint', () => {
  const css = postcss.parse(fs.readFileSync('src/styles.css', 'utf8'));
  const tracks = [];
  css.walkRules(rule => {
    if (rule.selector.endsWith('.calendar-line-chart')) {
      rule.walkDecls('grid-template-columns', decl => tracks.push(decl.value));
    }
  });
  assert(tracks.length > 0);
  for (const track of tracks) assert.match(track, /var\(--analytics-day-count/);
});

test('calendar side-control expansion is desktop-only, including keyboard focus', () => {
  const css = postcss.parse(fs.readFileSync('src/styles.css', 'utf8'));
  let count = 0;
  css.walkRules(rule => {
    if (!rule.selector.includes(':has(.calendar-product-context')) return;
    count += 1;
    assert.equal(rule.parent.type, 'atrule');
    assert.equal(rule.parent.name, 'media');
    assert.equal(rule.parent.params, '(min-width: 1181px)');
  });
  assert.equal(count, 5);
});

test('mobile calendar preserves date columns and a bounded scroll container', () => {
  const css = postcss.parse(fs.readFileSync('src/styles.css', 'utf8'));
  const gridRules = [];
  css.walkRules(rule => { if (rule.selector === '.calendar-booking-grid') gridRules.push(rule); });
  for (const rule of gridRules) rule.walkDecls('grid-template-columns', declaration => assert.notEqual(declaration.value, '1fr'));
  const page = fs.readFileSync('src/ui/pages/OpsCalendarPage.tsx', 'utf8');
  assert(page.includes('className="calendar-grid-scroll" role="region"'));
  assert(page.includes('onClick={() => onClick(rowIndex, colIndex)}'));
  assert(!page.includes('createBookingHold'));
});
