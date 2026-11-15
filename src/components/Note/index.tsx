import type {ReactNode} from 'react';
import clsx from 'clsx';
import styles from './styles.module.css';

type NoteType = 'math' | 'pitfall';

type Props = {
  /** math or pitfall. Sets the label and a subtle tint. */
  type?: NoteType;
  /** Escape hatch for a one-off label. A one-off used twice should become a type. */
  label?: string;
  children: ReactNode;
};

const LABEL: Record<NoteType, string> = {
  math: 'the math',
  pitfall: 'pitfall',
};

const TINT: Record<NoteType, string> = {
  math: styles.math,
  pitfall: styles.pitfall,
};

/** A callout in the reading flow, with a handwritten tag naming its type. */
export default function Note({type, label, children}: Props): ReactNode {
  const text = label ?? (type && LABEL[type]);
  if (!text) throw new Error('<Note> needs a type (math, pitfall) or a label');
  return (
    <div role="note" className={clsx(styles.note, type && TINT[type])}>
      <span className={styles.label}>{text}</span>
      <div className={styles.body}>{children}</div>
    </div>
  );
}
