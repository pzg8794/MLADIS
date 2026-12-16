const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const postcss = require('postcss');

const source = fs.readFileSync('src/ui/pages/OpsReservationsPage.tsx', 'utf8');

test('compact results retain all reservation column labels and the selection control', () => {
  const headers = [...source.matchAll(/<th>([^<]+)<\/th>/g)].map(match => match[1]);
  const labels = [...source.matchAll(/<td data-label="([^"]+)"/g)].map(match => match[1]);
  assert.equal(headers.length, 9);
  assert.deepEqual(labels, headers.slice(1));
  assert.match(source, /name="reservation-detail"/);
  const css = postcss.parse(fs.readFileSync('src/styles.css', 'utf8'));
  const labelsRendered = [];
  css.walkDecls('content', decl => {
    if (decl.parent.selector.includes('.ops-res-v4-table td[data-label]')) labelsRendered.push(decl.value);
  });
  assert.deepEqual(labelsRendered, ['attr(data-label)']);
});

test('reservation results, selection and entry each have a focusable scroll target', () => {
  assert.match(source, /aria-label="Reservation results" tabIndex=\{0\} key=\{safePage\}/);
  assert.match(source, /aria-label="Reservation details" tabIndex=\{0\} key=\{selected.key\}/);
  const entry = fs.readFileSync('src/ui/pages/OpsReservationCreatePage.tsx', 'utf8');
  assert.match(entry, /aria-label="New reservation form and summary" tabIndex=\{0\}/);
});
