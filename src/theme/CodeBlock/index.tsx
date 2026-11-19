import type {ReactNode} from 'react';
import CodeBlock from '@theme-original/CodeBlock';
import type CodeBlockType from '@theme/CodeBlock';
import type {WrapperProps} from '@docusaurus/types';
import styles from './styles.module.css';

type Props = WrapperProps<typeof CodeBlockType>;

const OUTPUT_TITLE = /(?:^|\s)title="Output"/;

/**
 * Every code block gets a small label naming its language. A block titled "Output" is
 * program output: the label reads "output", and it has no title bar and no line
 * numbers, so a one-line result stays one line.
 */
export default function CodeBlockWrapper(props: Props): ReactNode {
  const isOutput = props.title === 'Output' || OUTPUT_TITLE.test(props.metastring ?? '');
  const language =
    props.language ?? /(?:^|\s)language-(\S+)/.exec(props.className ?? '')?.[1] ?? 'text';
  const shown = isOutput
    ? {
        ...props,
        title: undefined,
        metastring: props.metastring?.replace(OUTPUT_TITLE, ''),
        showLineNumbers: false,
      }
    : props;
  return (
    <div className={styles.wrap}>
      <span className={styles.language}>{isOutput ? 'output' : language}</span>
      <CodeBlock {...shown} />
    </div>
  );
}
