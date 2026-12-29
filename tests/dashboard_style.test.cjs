const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const css = fs.readFileSync(path.join(__dirname, '../dirtywork/dashboard_assets/style.css'), 'utf8');

// The size in a `font` shorthand is the value before the optional line height and the family.
const sizes = [...css.matchAll(/(?<![\w-])font(-size)?\s*:\s*([^;}]+)/g)].map(([, size, value]) =>
  size ? value.trim() : value.split('/')[0].trim().split(/\s+/).filter(part => !/^\d00$/.test(part))[0])
  .filter(value => value !== 'inherit');

test('every text size is in rem and at least 0.75rem, so that it follows the browser', () => {
  assert.ok(sizes.length > 100);
  const lengths = sizes.flatMap(value => value.startsWith('clamp(')
    ? [value.slice(6).split(',')[0], value.split(',')[2].replace(')', '')] : [value]);
  // The root keeps the browser's own size.
  const wrong = lengths.filter(value => value !== '100%' && !(/^\d*\.?\d+rem$/.test(value) && parseFloat(value) >= 0.75));
  assert.deepEqual([...new Set(wrong)], []);
});

test('small print has a size of its own, not the browser step below its parent', () => {
  assert.match(css, /^small\{font-size:0\.75rem\}$/m);
});

test('columns that hold text grow with it', () => {
  const columns = [...css.matchAll(/\.(run-location-row|timeline-lane|funnel-row)\{[^}]*?grid-template-columns:([^;}]+)/g)];
  assert.equal(new Set(columns.map(([, name]) => name)).size, 3);
  // Only the floor of the flexible track may stay in pixels.
  assert.deepEqual(columns.map(([, , value]) => value.replace(/minmax\([^)]*\)/g, '')).filter(value => value.includes('px')), []);
  assert.match(css, /\.timeline-axis\{[^}]*margin:[^;}]* 4\.5rem[;}]/);
});

test('at narrow widths the stages wrap, a line count stays whole and the strip values stand in one line', () => {
  assert.match(css, /^@media\(max-width:25rem\)\{\.stages\{flex-wrap:wrap\}/m);
  assert.match(css, /^\.diff-count-add,\.diff-count-remove\{white-space:nowrap\}$/m);
  assert.match(css, /\.evidence-strip>div\{[^}]*grid-template-rows:subgrid/);
});

test('a long repository name in the top line breaks instead of widening the page', () => {
  assert.match(css, /^#next-text\{min-width:0;overflow-wrap:anywhere\}$/m);
});

test('the open tab looks like the selected filter button, on the surface colour', () => {
  const selected = '.run-filters button[aria-pressed=true],.tabs button[aria-selected=true]';
  assert.ok(css.includes(`${selected}{background:var(--surface);border-color:var(--accent);color:var(--accent)}`));
  // No other rule, in any theme, restyles the open tab.
  assert.equal(css.split('[aria-selected=true]').length, 2);
});

test('disabled review buttons in the hidden theme are dimmed less, to stay readable', () => {
  const opacity = [...css.matchAll(/:root\[data-theme=wopr\] \.review-buttons button:disabled\{opacity:([\d.]+)\}/g)];
  assert.equal(opacity.length, 1);
  assert.ok(Number(opacity[0][1]) >= 0.55);
});

test('the following row is sticky, and stays in its place in a window 520px high or less', () => {
  assert.match(css, /^\.review-following\{position:sticky;/m);
  assert.match(css, /^@media\(max-height:520px\)\{\.review-following\{position:static\}\}$/m);
});

test('a narrow-window rule does not repeat the smallest size', () => {
  const narrow = [...css.matchAll(/@media\(max-width:[^)]*\)\{((?:[^{}]|\{[^{}]*\})*)\}/g)];
  assert.ok(narrow.length > 5);
  assert.deepEqual(narrow.flatMap(([, rules]) => rules.match(/[^{}]+\{[^}]*font-size:0\.75rem[^}]*\}/g) || []), []);
});
