import type {ReactNode} from 'react';
import styles from './styles.module.css';

type Props = {
  /** Names the kind of block, for example "the math", "gotcha", "try it". */
  label: string;
  children: ReactNode;
};

/** A short callout with a handwritten tag. */
export default function Note({label, children}: Props): ReactNode {
  return (
    <div role="note" className={styles.note}>
      <span className={styles.label}>{label}</span>
      <div className={styles.body}>{children}</div>
    </div>
  );
}
