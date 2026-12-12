import {useRef, useState, type CSSProperties, type KeyboardEvent, type ReactNode} from 'react';
import clsx from 'clsx';
import useBaseUrl from '@docusaurus/useBaseUrl';
import IconAsset from '../IconAsset';
import figureStyles from '../Figure/styles.module.css';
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
  imageStyle?: CSSProperties;
};

/**
 * A diagram the reader can step through. It opens on the full diagram; Next walks
 * through the frames one step at a time, each with a sentence, and the last Next
 * returns to the full view. All frames are stacked in one grid cell, so switching
 * never shifts the page.
 */
export default function StepFigure({src, alt, caption, steps, imageStyle}: Props): ReactNode {
  const [step, setStep] = useState(0); // 0 is the full diagram
  const dialogRef = useRef<HTMLDialogElement>(null);
  const n = steps.length;
  const base = useBaseUrl(src);
  const zoomIconSrc = useBaseUrl('/img/zoom-in.svg');
  const closeIconSrc = useBaseUrl('/img/close.svg');
  const frames = [`${base}.svg`, ...steps.map((_, i) => `${base}.step-${i + 1}.svg`)];
  const currentCaption = step === 0 ? caption : steps[step - 1];
  const next = () => setStep((s) => (s + 1) % (n + 1));
  const back = () => setStep((s) => Math.max(0, s - 1));
  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'ArrowRight') next();
    if (e.key === 'ArrowLeft') back();
  };

  return (
    <figure className={figureStyles.figure} onKeyDown={onKey}>
      <button
        className={figureStyles.zoomButton}
        type="button"
        aria-label={`Zoom image: ${alt}`}
        onClick={() => dialogRef.current?.showModal()}>
        <img className={figureStyles.zoomIcon} src={zoomIconSrc} alt="" />
      </button>
      <div className={styles.frames}>
        {frames.map((f, i) => (
          <img
            key={f}
            className={clsx(styles.image, i === step && styles.shown)}
            style={imageStyle}
            src={f}
            alt={i === 0 ? alt : ''}
            aria-hidden={i !== step}
            loading="lazy"
            onClick={() => dialogRef.current?.showModal()}
          />
        ))}
      </div>
      <figcaption className={styles.caption}>
        <div className={styles.text} aria-live="polite">
          {currentCaption}
        </div>
        <div className={styles.controls}>
          {step > 0 && (
            <button type="button" className={clsx(styles.button, styles.back)} onClick={back}>
              <IconAsset
                file="arrow-single-right.svg"
                width={10}
                height={15}
                style={{transform: 'rotate(180deg)'}}
              />
              Back
            </button>
          )}
          <span className={styles.count}>{step === 0 ? `${n} steps` : `${step} / ${n}`}</span>
          <button type="button" className={clsx(styles.button, styles.primary)} onClick={next}>
            {step === 0 ? (
              <>
                Step through <IconAsset file="arrow-single-right.svg" width={10} height={15} />
              </>
            ) : step === n ? (
              'Show all'
            ) : (
              <>
                Next <IconAsset file="arrow-single-right.svg" width={10} height={15} />
              </>
            )}
          </button>
        </div>
      </figcaption>
      <dialog
        ref={dialogRef}
        className={figureStyles.zoom}
        aria-label={alt}
        onClick={(event) => {
          if (event.target === event.currentTarget) dialogRef.current?.close();
        }}>
        <button
          className={figureStyles.zoomClose}
          type="button"
          aria-label="Close enlarged image"
          onClick={() => dialogRef.current?.close()}>
          <img className={figureStyles.closeIcon} src={closeIconSrc} alt="" />
        </button>
        <img className={figureStyles.zoomImage} src={frames[step]} alt={alt} />
        <div className={styles.caption}>{currentCaption}</div>
      </dialog>
    </figure>
  );
}
