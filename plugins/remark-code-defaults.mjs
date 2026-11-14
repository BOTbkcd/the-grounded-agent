// Gives every fenced code block the same defaults, so pages never have to repeat
// them: line numbers on, and a language (plain `text` when the fence names none).
// The CodeBlock wrapper in src/theme shows the language as a label.

function walk(node, fn) {
  fn(node);
  if (node.children) for (const child of node.children) walk(child, fn);
}

export default function remarkCodeDefaults() {
  return (tree) => {
    walk(tree, (node) => {
      if (node.type !== 'code') return;
      if (!node.lang) node.lang = 'text';
      const meta = node.meta ?? '';
      if (!/(?:^|\s)showLineNumbers\b/.test(meta)) {
        node.meta = `${meta} showLineNumbers`.trim();
      }
    });
  };
}
