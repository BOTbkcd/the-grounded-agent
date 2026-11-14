import type {ReactNode} from 'react';
import styles from './styles.module.css';

/**
 * The "But wait…" section: doubts a reader is likely to have after the page, each
 * a card that opens to its answer. Collapsed by default, so the reader can try an
 * answer first. Use under a `## But wait…` heading:
 *
 *   <Questions>
 *     <Q ask="So is my system prompt secret?">Answer…</Q>
 *   </Questions>
 */
export function Questions({children}: {children: ReactNode}): ReactNode {
  return <div className={styles.list}>{children}</div>;
}

/** One question card. `ask` is one short line; the answer is the body. */
export function Q({ask, children}: {ask: ReactNode; children: ReactNode}): ReactNode {
  return (
    <details className={styles.card}>
      <summary className={styles.summary}>
        <span className={styles.bubble} aria-hidden="true">
          ?
        </span>
        <span className={styles.ask}>{ask}</span>
        <span className={styles.toggle} aria-hidden="true">
          +
        </span>
      </summary>
      <div className={styles.answer}>{children}</div>
    </details>
  );
}
