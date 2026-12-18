const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const postcss = require('postcss');

const read = file => fs.readFileSync(file, 'utf8');
const django = page => read('../airbnb_agent/bookings/templates/bookings/modern_ops_' + page + '.html');
const react = page => read('src/ui/pages/' + page + 'Page.tsx');

test('both console renderers expose named keyboard scroll targets', () => {
  for (const source of [
    ...['agent', 'maintenance', 'payments', 'customers', 'stays'].map(django),
    ...['Dashboard', 'Admin', 'OpsDeposits', 'OpsReports', 'OpsSettings', 'OpsWorkboard'].map(react),
  ]) {
    assert.match(source, /<main [^>]*tabindex=(?:"0"|\{0\})[^>]*aria-label=/i);
  }
  const css = postcss.parse(read('src/styles.css'));
  const containers = [];
  css.walkDecls('container', rule => {
    if (/^(console|records) /.test(rule.value)) containers.push(rule.value);
  });
  assert.ok(containers.includes('console / inline-size'));
  assert.ok(containers.includes('records / inline-size'));
});

test('compact records match all non-selection column headers, including report translations', () => {
  for (const source of [django('customers'), django('payments'), django('maintenance'), django('agent'), react('OpsDeposits')]) {
    const headers = [...source.matchAll(/<th(?: [^>]*)?>([^<]+)/g)].map(m => m[1].trim()).filter(Boolean);
    const labels = [...source.matchAll(/<td data-label="([^"]+)"/g)].map(m => m[1]);
    assert.ok(headers.length > 0);
    if (source === django('maintenance')) {
      // Mixed tables intentionally distinguish property expenses from website estimates.
      const render = (cells, feature) => cells.map(cell => cell.replace(
        /{% if (?:features|row\.feature) %}(.*?)(?:{% else %}(.*?))?{% endif %}/g,
        (_, yes, no) => feature ? yes : no || ''));
      assert.deepEqual(render(labels, false), render(headers, false).map(h => h.replace('Assigned To', 'Assigned to')));
      assert.deepEqual(render(labels, true), ['Title','Area','Jobs','Assigned to','Priority','Manual estimate','Updated','Status']);
    } else assert.deepEqual(labels, headers);
  }
  const report = react('OpsReports');
  assert.deepEqual([...report.matchAll(/data-label=\{columnLabels\[(\d+)\]\}/g)].map(m => Number(m[1])), [0, 1, 2, 3, 4, 5]);
});

test('long tables retain a separate focusable region and the original table', () => {
  for (const source of [django('customers'), django('payments'), django('maintenance'), react('OpsDeposits'), react('OpsReports')]) {
    assert.match(source, /ops-data-pane" tabindex=(?:"0"|\{0\}) role="region" aria-label="[^"]+">\s*<table/i);
  }
});
