import type {ReactNode} from 'react';
import clsx from 'clsx';
import styles from './styles.module.css';

type Verdict = 'worth-it' | 'situational' | 'skip';

type Props = {
  /** math, pitfall, verdict or pick. Sets the label and a subtle tint. */
  type?: 'math' | 'pitfall' | 'verdict' | 'pick';
  /** Verdict notes: worth-it, situational or skip. */
  value?: Verdict;
  /** Pick notes: when the pick was made, for example "2026-11". */
  date?: string;
  /** Escape hatch for a one-off label. A one-off used twice should become a type. */
  label?: string;
  children: ReactNode;
};

const VERDICT_LABEL: Record<Verdict, string> = {
  'worth-it': 'worth it',
  situational: 'situational',
  skip: 'skip',
};

function labelFor({type, value, date, label}: Omit<Props, 'children'>): string {
  if (label) return label;
  switch (type) {
    case 'math':
      return 'the math';
    case 'pitfall':
      return 'pitfall';
    case 'verdict':
      if (!value) throw new Error('<Note type="verdict"> needs value="worth-it|situational|skip"');
      return `verdict: ${VERDICT_LABEL[value]}`;
    case 'pick':
      if (!date) throw new Error('<Note type="pick"> needs date="YYYY-MM"');
      return `current pick · ${date}`;
    default:
      throw new Error('<Note> needs a type (math, pitfall, verdict, pick) or a label');
  }
}

/** A callout in the reading flow, with a handwritten tag naming its type. */
export default function Note(props: Props): ReactNode {
  const {type, children} = props;
  return (
    <div role="note" className={clsx(styles.note, type && styles[type])}>
      <span className={styles.label}>{labelFor(props)}</span>
      <div className={styles.body}>{children}</div>
    </div>
  );
}
