import {useEffect, useRef, type ReactNode} from 'react';
import clsx from 'clsx';
import rough from 'roughjs';
import styles from './styles.module.css';

const SVG_NS = 'http://www.w3.org/2000/svg';
const generator = rough.generator();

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
  const noteRef = useRef<HTMLDivElement>(null);
  const outlineRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    const note = noteRef.current;
    const svg = outlineRef.current;
    if (!note || !svg) return;

    const draw = () => {
      const {width, height} = note.getBoundingClientRect();
      if (width < 6 || height < 6) return;
      svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
      const shape = generator.rectangle(3, 3, width - 6, height - 6, {
        roughness: 1.2,
        strokeWidth: 1.2,
        seed: 7,
      });
      svg.replaceChildren(...generator.toPaths(shape).map(({d, strokeWidth}) => {
        const path = document.createElementNS(SVG_NS, 'path');
        path.setAttribute('d', d);
        path.setAttribute('fill', 'none');
        path.setAttribute('stroke', 'var(--note-outline)');
        path.setAttribute('stroke-width', `${strokeWidth}`);
        return path;
      }));
    };

    draw();
    const observer = new ResizeObserver(draw);
    observer.observe(note);
    return () => observer.disconnect();
  }, []);

  return (
    <div ref={noteRef} role="note" className={clsx(styles.note, type && styles[type])}>
      <svg ref={outlineRef} className={styles.outline} aria-hidden="true" focusable="false" />
      <span className={styles.label}>{labelFor(props)}</span>
      <div className={styles.body}>{children}</div>
    </div>
  );
}
