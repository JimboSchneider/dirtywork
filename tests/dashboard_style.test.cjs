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

test('the following row is sticky, and stays in its place in a window 520px high or less', () => {
  assert.match(css, /^\.review-following\{position:sticky;/m);
  assert.match(css, /^@media\(max-height:520px\)\{\.review-following\{position:static\}\}$/m);
});

test('a narrow-window rule does not repeat the smallest size', () => {
  const narrow = [...css.matchAll(/@media\(max-width:[^)]*\)\{((?:[^{}]|\{[^{}]*\})*)\}/g)];
  assert.ok(narrow.length > 5);
  assert.deepEqual(narrow.flatMap(([, rules]) => rules.match(/[^{}]+\{[^}]*font-size:0\.75rem[^}]*\}/g) || []), []);
});
