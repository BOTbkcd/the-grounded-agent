import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import remarkCodeFile, {extract} from './remark-code-file.mjs';

const SRC = `import x

# region a
def f():
    # region inner
    return 1
    # endregion inner
# endregion a

# region b
y = 2
# endregion b
`;

test('whole file drops marker lines', () => {
  assert.equal(extract(SRC), 'import x\n\ndef f():\n    return 1\n\ny = 2');
});

test('region is dedented and trimmed', () => {
  assert.equal(extract(SRC, 'b'), 'y = 2');
  assert.equal(extract(SRC, 'a'), 'def f():\n    return 1');
});

test('missing region throws', () => {
  assert.throws(() => extract(SRC, 'nope'), /region "nope" not found/);
});

test('plugin fills the code node and removes file= from meta', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'rcf-'));
  fs.writeFileSync(path.join(root, 's.py'), SRC);
  const node = {type: 'code', lang: 'python', meta: 'title="T" file=s.py#b', value: ''};
  remarkCodeFile({root})({type: 'root', children: [node]}, {path: 'page.mdx'});
  assert.equal(node.value, 'y = 2');
  assert.equal(node.meta, 'title="T"');
});

test('plugin rejects paths outside the repo and missing files', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'rcf-'));
  const run = (meta) =>
    remarkCodeFile({root})(
      {type: 'root', children: [{type: 'code', meta, value: ''}]},
      {path: 'page.mdx'},
    );
  assert.throws(() => run('file=../etc/passwd'), /leaves the repo/);
  assert.throws(() => run('file=missing.py'), /file not found/);
});

test('several regions are joined with a blank line', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'rcf-'));
  fs.writeFileSync(path.join(dir, 'f.py'), SRC);
  const tree = {type: 'root', children: [{type: 'code', meta: 'file=f.py#b,a', value: ''}]};
  remarkCodeFile({root: dir})(tree, {path: 'page.mdx'});
  assert.equal(tree.children[0].value, 'y = 2\n\ndef f():\n    return 1');
});
