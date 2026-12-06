import {
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type CSSProperties,
  type ReactNode,
} from 'react';
import CodeBlock from '@theme-original/CodeBlock';
import type CodeBlockType from '@theme/CodeBlock';
import type {WrapperProps} from '@docusaurus/types';
import styles from './styles.module.css';

type Props = WrapperProps<typeof CodeBlockType> & {maxLines?: number};

const OUTPUT_TITLE = /(?:^|\s)title="Output"/;
const MAX_LINES = /(?:^|\s)maxLines=(\d+)(?=\s|$)/;

/**
 * Every code block gets a small label naming its language. A block titled "Output" is
 * program output: the label reads "output", and it has no title bar and no line
 * numbers, so a one-line result stays one line.
 */
export default function CodeBlockWrapper(props: Props): ReactNode {
  const {maxLines: propMaxLines, ...codeProps} = props;
  const maxLines = propMaxLines ?? Number(MAX_LINES.exec(props.metastring ?? '')?.[1]);
  const isCollapsible = Number.isSafeInteger(maxLines) && maxLines > 0;
  const [expanded, setExpanded] = useState(false);
  const id = useId();
  const codeRef = useRef<HTMLDivElement>(null);
  const transitionStart = useRef<number | null>(null);

  useLayoutEffect(() => {
    const pre = codeRef.current?.querySelector('pre');
    const start = transitionStart.current;
    if (!pre || start === null) return;

    let frame = 0;
    const onTransitionEnd = (event: TransitionEvent) => {
      if (event.propertyName !== 'max-height') return;
      transitionStart.current = null;
    };
    pre.addEventListener('transitionend', onTransitionEnd);

    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      pre.style.maxHeight = expanded ? 'none' : '';
      transitionStart.current = null;
    } else if (expanded) {
      pre.style.maxHeight = 'none';
      const target = `${pre.getBoundingClientRect().height}px`;
      pre.style.maxHeight = `${start}px`;
      frame = requestAnimationFrame(() => {
        pre.style.maxHeight = target;
      });
    } else {
      const transition = pre.style.transition;
      pre.style.transition = 'none';
      pre.style.maxHeight = '';
      const target = getComputedStyle(pre).maxHeight;
      pre.style.maxHeight = `${start}px`;
      pre.getBoundingClientRect();
      pre.style.transition = transition;
      frame = requestAnimationFrame(() => {
        pre.style.maxHeight = target;
      });
    }

    return () => {
      cancelAnimationFrame(frame);
      pre.removeEventListener('transitionend', onTransitionEnd);
    };
  }, [expanded]);

  const isOutput = props.title === 'Output' || OUTPUT_TITLE.test(props.metastring ?? '');
  const metastring = props.metastring?.replace(MAX_LINES, '').trim();
  const language =
    props.language ?? /(?:^|\s)language-(\S+)/.exec(props.className ?? '')?.[1] ?? 'text';
  const shown = isOutput
    ? {
        ...codeProps,
        title: undefined,
        metastring: metastring?.replace(OUTPUT_TITLE, ''),
        showLineNumbers: false,
      }
    : {...codeProps, metastring};
  return (
    <div className={isCollapsible ? `${styles.wrap} ${styles.hasToggle}` : styles.wrap}>
      <span className={styles.language}>{isOutput ? 'output' : language}</span>
      <div
        id={id}
        ref={codeRef}
        className={isCollapsible && !expanded ? styles.collapsed : undefined}
        style={
          isCollapsible
            ? ({'--code-block-max-lines': maxLines} as CSSProperties)
            : undefined
        }>
        <CodeBlock {...shown} />
      </div>
      {isCollapsible && (
        <button
          type="button"
          className={styles.toggle}
          title={expanded ? 'Collapse code block' : 'Expand code block'}
          aria-label={expanded ? 'Collapse code block' : 'Expand code block'}
          aria-expanded={expanded}
          aria-controls={id}
          onClick={() => {
            transitionStart.current =
              codeRef.current?.querySelector('pre')?.getBoundingClientRect().height ?? null;
            setExpanded((value) => !value);
          }}>
          <svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18">
            <path d={expanded ? 'M7 14l5-5 5 5' : 'M7 10l5 5 5-5'} />
          </svg>
        </button>
      )}
    </div>
  );
}
