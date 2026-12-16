const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const postcss = require('postcss');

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
