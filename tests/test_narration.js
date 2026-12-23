'use strict';

// node --test tests/test_narration.js
const assert = require('node:assert/strict');
const { test } = require('node:test');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// Only the text helpers are needed. Don't run the listener's install callback.
const context = { setImmediate() {} };
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '..', 'hook.js'), 'utf8'), context);
const { confirmedNarration, sameDisplayedPage } = context;

const suffix = 'は、本当に、できるのだろうか。';
const labels = [
  { text: 'ああ、でも。', y: -6404 },
  { text: '自分', y: -6451 },
  { text: suffix, y: -6451 },
];

test('unquoted narration uses the actual rendered variant, not the script or prior page', () => {
  const page = '自分' + suffix;
  assert.equal(confirmedNarration(labels, page), page);
  assert.equal(confirmedNarration(labels, 'わたし' + suffix), '');
  assert.equal(confirmedNarration(labels, suffix), '');
  assert.equal(confirmedNarration(labels, 'ああ、でも。'), '');
  assert.equal(confirmedNarration(labels.slice(0, -1), page), '');
  assert.equal(confirmedNarration([], page), '');
  assert.equal(confirmedNarration(labels, ''), '');
  assert.equal(sameDisplayedPage('[&自分:わたし]' + suffix + '[r]', page), false);
});

test('a variant mid-sentence and a second line form one page, not two fragments', () => {
  const tail = [
    { text: '前のページ。', y: -341 },
    { text: '私は一人、最奥で', y: -388 },
    { text: '彼', y: -388 },
    { text: 'を待つ。', y: -388 },
    { text: '一番最初に抱いた、一番大切な、一番儚い想いと共に。', y: -435 },
  ];
  const first = '私は一人、最奥で彼を待つ。';
  const second = tail[4].text;
  assert.equal(confirmedNarration(tail, first + second), first + '\n' + second);
  assert.equal(confirmedNarration(tail, first), '');
  assert.equal(confirmedNarration(tail, first.replace('彼', '彼女') + second), '');
});

test('ordinary formatted pages and previously recovered pages are not published twice', () => {
  assert.equal(sameDisplayedPage('[line 3]ああ、でも。[r]', 'ああ、でも。'), true);
  assert.equal(sameDisplayedPage('[#雪:ゆき][r]だった。[r]', '雪\nだった。'), true);
  assert.equal(sameDisplayedPage('自分' + suffix, '自分' + suffix), true);
  assert.equal(sameDisplayedPage('ああ、でも。', '自分' + suffix), false);
});
