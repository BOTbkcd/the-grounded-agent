import assert from 'node:assert/strict';
import test from 'node:test';
import remarkCodeDefaults from './remark-code-defaults.mjs';

const run = (node) => {
  const tree = {type: 'root', children: [node]};
  remarkCodeDefaults()(tree);
  return tree.children[0];
};

test('adds line numbers and keeps other meta', () => {
  const node = run({type: 'code', lang: 'python', meta: 'title="One turn"'});
  assert.equal(node.meta, 'title="One turn" showLineNumbers');
});

test('a fence without a language becomes text', () => {
  const node = run({type: 'code', lang: null, meta: null});
  assert.equal(node.lang, 'text');
  assert.equal(node.meta, 'showLineNumbers');
});

test('does not add line numbers twice', () => {
  const node = run({type: 'code', lang: 'bash', meta: 'showLineNumbers'});
  assert.equal(node.meta, 'showLineNumbers');
});
