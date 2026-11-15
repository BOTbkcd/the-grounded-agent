import {useEffect, useId, useRef, useState, type ReactNode} from 'react';
import clsx from 'clsx';
import rough from 'roughjs';
import styles from './styles.module.css';

type AsideType = 'try' | 'design';

const LABEL: Record<AsideType, string> = {try: 'try it', design: 'design note'};
const WIDE = '(min-width: 1280px)'; // margin layout; matches styles.module.css
const SVG_NS = 'http://www.w3.org/2000/svg';
const generator = rough.generator();

/**
 * A margin note written inline: `text.<Aside>note</Aside> more text`.
 * Wide screens: a numbered margin note. Narrow screens: tap the number to open it.
 * Hovering or focusing the number or the note lights up both, and on wide screens
 * draws a bracket to the right of the note.
 * `type="try"` (something to run or change) and `type="design"` (why I chose X)
 * add a small label and their own color.
 */
export default function Aside({type, children}: {type?: AsideType; children: ReactNode}): ReactNode {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(false);
  const wrapRef = useRef<HTMLSpanElement>(null);
  const noteRef = useRef<HTMLSpanElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const on = () => setActive(true);
  const off = () => setActive(false);

  // Draw the bracket when the pair lights up; retract it when it goes dark.
  useEffect(() => {
    const svg = svgRef.current;
    const note = noteRef.current;
    if (!svg || !note) return;
    if (!active) {
      svg.querySelectorAll('path').forEach((p) => p.style.setProperty('stroke-dashoffset', '1'));
      return;
    }
    if (!window.matchMedia(WIDE).matches) return;
    const rect = note.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const box = svg.getBoundingClientRect();
    const top = rect.top - box.top + 2;
    const bottom = rect.bottom - box.top - 2;
    const x = rect.right - box.left + 8;
    const shape = generator.linearPath(
      [
        [x, top],
        [x + 7, top + 2],
        [x + 8, bottom - 2],
        [x, bottom],
      ],
      {roughness: 1.1, strokeWidth: 1.6, seed: 7},
    );
    svg.replaceChildren();
    for (const p of generator.toPaths(shape)) {
      const path = document.createElementNS(SVG_NS, 'path');
      path.setAttribute('d', p.d);
      path.setAttribute('pathLength', '1');
      path.style.setProperty('stroke-dashoffset', '1');
      svg.appendChild(path);
    }
    requestAnimationFrame(() =>
      svg.querySelectorAll('path').forEach((p) => p.style.setProperty('stroke-dashoffset', '0')),
    );
  }, [active]);

  return (
    <span ref={wrapRef} className={clsx(styles.aside, type && styles[type], active && styles.active)}>
      <svg ref={svgRef} className={styles.bracket} aria-hidden="true" focusable="false" />
      <button
        type="button"
        className={styles.marker}
        aria-expanded={open}
        aria-controls={id}
        aria-label="Show note"
        onClick={() => setOpen(!open)}
        onMouseEnter={on}
        onMouseLeave={off}
        onFocus={on}
        onBlur={off}
      />
      <span
        ref={noteRef}
        id={id}
        role="note"
        className={clsx(styles.note, open && styles.open)}
        onMouseEnter={on}
        onMouseLeave={off}>
        {type && <span className={styles.label}>{LABEL[type]}</span>}
        {children}
      </span>
    </span>
  );
}
