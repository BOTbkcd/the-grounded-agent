import {useEffect, useRef, type ReactNode} from 'react';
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

/** One question card. `ask` is one short line; the answer is the body. */
export function Q({ask, children}: {ask: ReactNode; children: ReactNode}): ReactNode {
  const cardRef = useRef<HTMLDetailsElement>(null);
  const outlineRef = useRef<SVGSVGElement>(null);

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
    <details ref={cardRef} className={styles.card}>
      <summary className={styles.summary}>
        <svg ref={outlineRef} className={styles.outline} aria-hidden="true" focusable="false" />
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
