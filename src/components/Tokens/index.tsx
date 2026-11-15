import type {ReactNode} from 'react';
import styles from './styles.module.css';

type Props = {
  /** Token texts in order, from the experiment's results file. */
  pieces: string[];
};

/**
 * Text split into tokens, one chip per token, the way the tokenizer sees it.
 * Spaces are shown as a faint dot so a leading space is visible. Data comes from
 * an experiment's results file, never typed in.
 */
export default function Tokens({pieces}: Props): ReactNode {
  return (
    <figure className={styles.figure}>
      <div className={styles.chips} aria-label={`${pieces.length} tokens: ${pieces.join(' | ')}`}>
        {pieces.map((p, i) => (
          <span key={i} className={styles.chip} data-tone={i % 5} aria-hidden="true">
            {p.split(' ').map((part, j) => (
              <span key={j}>
                {j > 0 && <span className={styles.space}>·</span>}
                {part}
              </span>
            ))}
          </span>
        ))}
      </div>
      <figcaption className={styles.count}>{pieces.length} tokens</figcaption>
    </figure>
  );
}
