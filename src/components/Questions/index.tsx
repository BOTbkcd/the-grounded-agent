import {useEffect, useId, useRef, useState, type ReactNode} from 'react';
import clsx from 'clsx';
import rough from 'roughjs';
import styles from './styles.module.css';

const SVG_NS = 'http://www.w3.org/2000/svg';
const generator = rough.generator();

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

type QProps = {
  /** One short line. */
  ask: ReactNode;
  /**
   * A "Pause and think" card on its own in the page, before a reveal: it gets a
   * handwritten "pause and think" tag, so it reads as "stop and guess", not as a
   * stray FAQ entry.
   */
  pause?: boolean;
  children: ReactNode;
};

/** One question card. The answer is the body, hidden until the reader opens it. */
export function Q({ask, pause, children}: QProps): ReactNode {
  const cardRef = useRef<HTMLDivElement>(null);
  const outlineRef = useRef<SVGSVGElement>(null);
  const answerId = useId();
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    const card = cardRef.current;
    const svg = outlineRef.current;
    if (!card || !svg) return;

    const draw = () => {
      const width = card.clientWidth;
      const height = card.clientHeight;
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
        path.setAttribute('stroke', 'var(--question-outline)');
        path.setAttribute('stroke-width', `${strokeWidth}`);
        return path;
      }));
    };

    draw();
    const observer = new ResizeObserver(draw);
    observer.observe(card);
    return () => observer.disconnect();
  }, []);

  return (
    <div
      ref={cardRef}
      className={clsx(styles.card, pause && styles.pause, expanded && styles.expanded)}
    >
      <button
        type="button"
        id={`${answerId}-toggle`}
        className={styles.summary}
        aria-expanded={expanded}
        aria-controls={`${answerId}-answer`}
        onClick={() => setExpanded((value) => !value)}
      >
        {pause && <span className={styles.tag}>pause and think</span>}
        <svg ref={outlineRef} className={styles.outline} aria-hidden="true" focusable="false" />
        <span className={styles.bubble} aria-hidden="true">
          ?
        </span>
        <span className={styles.ask}>{ask}</span>
        <span className={styles.toggle} aria-hidden="true">
          +
        </span>
      </button>
      <div
        id={`${answerId}-answer`}
        className={styles.answerClip}
        aria-hidden={!expanded}
        inert={!expanded}
      >
        <div className={styles.answerInner}>
          <div className={styles.answer}>{children}</div>
        </div>
      </div>
    </div>
  );
}
