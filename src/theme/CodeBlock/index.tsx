import type {ReactNode} from 'react';
import CodeBlock from '@theme-original/CodeBlock';
import type CodeBlockType from '@theme/CodeBlock';
import type {WrapperProps} from '@docusaurus/types';
import styles from './styles.module.css';

type Props = WrapperProps<typeof CodeBlockType>;

/** Every code block gets a small label naming its language. */
export default function CodeBlockWrapper(props: Props): ReactNode {
  const language =
    props.language ?? /(?:^|\s)language-(\S+)/.exec(props.className ?? '')?.[1] ?? 'text';
  return (
    <div className={styles.wrap}>
      <span className={styles.language}>{language}</span>
      <CodeBlock {...props} />
    </div>
  );
}
