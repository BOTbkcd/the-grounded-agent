const WORDS_PER_MINUTE = 200;
const EXTRA_SECONDS_PER_DIAGRAM = 30;
const SECONDS_PER_CODE_LINE = 2;
const HIDE_AT_MINUTES = 20;

function countWords(value) {
  return value.trim().split(/\s+/).filter(Boolean).length;
}

function collectStats(node, stats) {
  const isMdxElement =
    node.type === 'mdxJsxFlowElement' || node.type === 'mdxJsxTextElement';

  if (node.type === 'code') {
    stats.codeLines += node.value.split('\n').filter((line) => line.trim()).length;
    return;
  }

  if (isMdxElement && node.name === 'CodeBlock') {
    stats.codeLines += 1;
    return;
  }

  if (
    node.type === 'image' ||
    (isMdxElement && ['Figure', 'StepFigure', 'img'].includes(node.name))
  ) {
    stats.diagrams += 1;
  }

  if (node.type === 'text' || node.type === 'inlineCode') {
    stats.words += countWords(node.value);
  }

  for (const child of node.children ?? []) {
    collectStats(child, stats);
  }
}

function getFrontMatter(tree) {
  const yaml = tree.children.find((n) => n.type === 'yaml');
  if (!yaml) return {};
  const result = {};
  for (const line of yaml.value.split('\n')) {
    const m = /^(\w+):\s*(.+)$/.exec(line.trim());
    if (m) result[m[1]] = m[2];
  }
  return result;
}

export default function remarkReadingTime() {
  return (tree) => {
    const fm = getFrontMatter(tree);
    if (fm.hide_reading_time === 'true') return;

    const stats = {words: 0, codeLines: 0, diagrams: 0};
    collectStats(tree, stats);

    const minutes = Math.ceil(
      stats.words / WORDS_PER_MINUTE +
        (stats.codeLines * SECONDS_PER_CODE_LINE +
          stats.diagrams * EXTRA_SECONDS_PER_DIAGRAM) /
          60,
    );
    if (minutes === 0 || minutes >= HIDE_AT_MINUTES) return;

    const titleIndex = tree.children.findIndex(
      (child) => child.type === 'heading' && child.depth === 1,
    );
    const label = {
      type: 'paragraph',
      data: {hProperties: {className: ['reading-time']}},
      children: [{type: 'text', value: `${minutes} min read`}],
    };
    const insertIndex =
      titleIndex >= 0
        ? titleIndex + 1
        : tree.children.findIndex((child) => child.type !== 'yaml');
    tree.children.splice(insertIndex < 0 ? tree.children.length : insertIndex, 0, label);
  };
}
