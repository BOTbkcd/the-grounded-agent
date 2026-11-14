// Pulls code from real files into fenced code blocks, so the book never shows
// hand-typed code.
//
//   ```python title="Embed with a cache" file=grounded/embedding_cache.py#embed_cached
//   ```
//
// `file` is a path from the repo root. `#name` selects the lines between
// `# region name` and `# endregion name` (or `// region`, for TypeScript), and
// `#a,b` joins several regions with a blank line (imports plus a first step). Regions
// survive edits that move lines around, which line numbers would not. Without
// `#name` the whole file is used. Marker lines never appear in the output.
// A missing file or region fails the build.

import fs from 'node:fs';
import path from 'node:path';

const MARKER = /^\s*(?:#|\/\/)\s*(region|endregion)\s+(\S+)\s*$/;

export function extract(source, region) {
  const lines = source.split('\n');
  let picked = lines;
  if (region) {
    const start = lines.findIndex((l) => {
      const m = MARKER.exec(l);
      return m && m[1] === 'region' && m[2] === region;
    });
    const end = lines.findIndex((l, i) => {
      const m = MARKER.exec(l);
      return i > start && m && m[1] === 'endregion' && m[2] === region;
    });
    if (start === -1 || end === -1) {
      throw new Error(`region "${region}" not found (needs "region" and "endregion" markers)`);
    }
    picked = lines.slice(start + 1, end);
  }
  picked = picked.filter((l) => !MARKER.test(l));
  while (picked.length && picked[0].trim() === '') picked.shift();
  while (picked.length && picked[picked.length - 1].trim() === '') picked.pop();
  const indents = picked.filter((l) => l.trim()).map((l) => l.match(/^\s*/)[0].length);
  const cut = indents.length ? Math.min(...indents) : 0;
  return picked.map((l) => l.slice(cut)).join('\n');
}

function walk(node, fn) {
  fn(node);
  if (node.children) for (const child of node.children) walk(child, fn);
}

export default function remarkCodeFile(options = {}) {
  const root = options.root ?? process.cwd();
  return (tree, file) => {
    walk(tree, (node) => {
      if (node.type !== 'code' || !node.meta) return;
      const m = /(?:^|\s)file=(\S+)/.exec(node.meta);
      if (!m) return;
      const [rel, region] = m[1].split('#');
      const abs = path.resolve(root, rel);
      const where = `${file.path ?? 'unknown page'}: ${m[1]}`;
      if (!abs.startsWith(root + path.sep)) throw new Error(`${where}: path leaves the repo`);
      if (!fs.existsSync(abs)) throw new Error(`${where}: file not found`);
      try {
        const source = fs.readFileSync(abs, 'utf8');
        const regions = region ? region.split(',') : [undefined];
        node.value = regions.map((r) => extract(source, r)).join('\n\n');
      } catch (e) {
        throw new Error(`${where}: ${e.message}`);
      }
      node.meta = node.meta.replace(m[0], '').trim() || null;
    });
  };
}
