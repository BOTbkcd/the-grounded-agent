import {useState, type KeyboardEvent, type ReactNode} from 'react';
import clsx from 'clsx';
import useBaseUrl from '@docusaurus/useBaseUrl';
import styles from './styles.module.css';

type Props = {
  /** Path of the full diagram without `.svg`. Step frames are `<src>.step-N.svg`. */
  src: string;
  /** Describes the whole diagram. */
  alt: string;
  /** States the takeaway; shown with the full diagram. */
  caption: ReactNode;
  /** One sentence per step, in order. Frame N shows step N. */
  steps: ReactNode[];
};

/**
 * A diagram the reader can step through. It opens on the full diagram; Next walks
 * through the frames one step at a time, each with a sentence, and the last Next
 * returns to the full view. All frames are stacked in one grid cell, so switching
 * never shifts the page.
 */
export default function StepFigure({src, alt, caption, steps}: Props): ReactNode {
  const [step, setStep] = useState(0); // 0 is the full diagram
  const n = steps.length;
  const base = useBaseUrl(src);
  const frames = [`${base}.svg`, ...steps.map((_, i) => `${base}.step-${i + 1}.svg`)];
  const next = () => setStep((s) => (s + 1) % (n + 1));
  const back = () => setStep((s) => Math.max(0, s - 1));
  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'ArrowRight') next();
    if (e.key === 'ArrowLeft') back();
  };

  return (
    <figure className={styles.figure} onKeyDown={onKey}>
      <div className={styles.frames}>
        {frames.map((f, i) => (
          <img
            key={f}
            className={clsx(styles.image, i === step && styles.shown)}
            src={f}
            alt={i === 0 ? alt : ''}
            aria-hidden={i !== step}
            loading="lazy"
          />
        ))}
      </div>
      <figcaption className={styles.caption}>
        <div className={styles.text} aria-live="polite">
          {step === 0 ? caption : steps[step - 1]}
        </div>
        <div className={styles.controls}>
          {step > 0 && (
            <button type="button" className={clsx(styles.button, styles.back)} onClick={back}>
              ← Back
            </button>
          )}
          <span className={styles.count}>{step === 0 ? `${n} steps` : `${step} / ${n}`}</span>
          <button type="button" className={clsx(styles.button, styles.primary)} onClick={next}>
            {step === 0 ? 'Step through →' : step === n ? 'Show all' : 'Next →'}
          </button>
        </div>
      </figcaption>
    </figure>
  );
}
