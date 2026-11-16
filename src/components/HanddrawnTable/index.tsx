import {useEffect, useRef, type ReactNode} from 'react';
import rough from 'roughjs';
import styles from './styles.module.css';

const SVG_NS = 'http://www.w3.org/2000/svg';
const generator = rough.generator();

export function HanddrawnTable({children}: {children: ReactNode}): ReactNode {
  const frameRef = useRef<HTMLDivElement>(null);
  const outlineRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    const frame = frameRef.current;
    const outline = outlineRef.current;
    if (!frame || !outline) return;

    const draw = () => {
      const table = frame.querySelector('table');
      if (!table) return;

      const frameBounds = frame.getBoundingClientRect();
      const tableBounds = table.getBoundingClientRect();
      if (tableBounds.width < 6 || tableBounds.height < 6) return;

      outline.setAttribute('viewBox', `0 0 ${frame.clientWidth} ${frame.clientHeight}`);
      const shape = generator.rectangle(
        tableBounds.left - frameBounds.left + 2,
        tableBounds.top - frameBounds.top + 2,
        tableBounds.width - 4,
        tableBounds.height - 4,
        {roughness: 1.2, strokeWidth: 1.2, seed: 19},
      );

      outline.replaceChildren(...generator.toPaths(shape).map(({d, strokeWidth}) => {
        const path = document.createElementNS(SVG_NS, 'path');
        path.setAttribute('d', d);
        path.setAttribute('fill', 'none');
        path.setAttribute('stroke', 'var(--fd-border)');
        path.setAttribute('stroke-width', `${strokeWidth}`);
        return path;
      }));
    };

    draw();
    const observer = new ResizeObserver(draw);
    observer.observe(frame);
    return () => observer.disconnect();
  }, []);

  return (
    <div ref={frameRef} className={styles.frame}>
      <div className={styles.content}>{children}</div>
      <svg ref={outlineRef} className={styles.outline} aria-hidden="true" focusable="false" />
    </div>
  );
}
