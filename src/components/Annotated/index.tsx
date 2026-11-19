import {useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode} from 'react';
import clsx from 'clsx';
import rough from 'roughjs';
import styles from './styles.module.css';

export type NoteSpec = {
  /** 1-based line of the code block the note points at. */
  line: number;
  text: ReactNode;
  /** Arrow shape. Defaults to straight, or a curve up when the note was nudged down. */
  arrow?: 'straight' | 'up' | 'down';
};

type Layout = {lineY: number[]; noteTop: number[]};

const generator = rough.generator();
const ARROW_W = 40;
const NOTE_LINE = 12; // y of a note's first text line, from its top

/** A hand-drawn arrow from the note (right end) to the code line (left tip). */
function arrowPath(dy: number, bend: number, seed: number): string {
  const top = Math.min(0, dy) - 8;
  const y = (v: number) => v - top;
  const from: [number, number] = [ARROW_W, y(0)];
  const tip: [number, number] = [2, y(dy)];
  // Leave the note and enter the head horizontally, and bend in between,
  // so the line meets the horizontal arrow head straight on.
  const out: [number, number] = [ARROW_W - 9, y(0)];
  const into: [number, number] = [13, y(dy)];
  const mid: [number, number] = [ARROW_W / 2, y(dy / 2 + bend)];
  const head = (a: number): [number, number] => [tip[0] + 7, tip[1] + a];
  const opts = {roughness: 1.2, strokeWidth: 1.6, seed};
  const draw = (d: ReturnType<typeof generator.curve>) =>
    generator.toPaths(d).map((p) => p.d).join(' ');
  return [
    draw(generator.curve([from, out, mid, into, tip], opts)),
    draw(generator.linearPath([head(-5), tip, head(5)], {...opts, seed: seed + 1})),
  ].join(' ');
}

/**
 * Code with handwritten notes beside it. Wrap one fenced code block:
 *
 *   <Annotated notes={[{line: 3, text: 'Why this matters'}]}>
 *   ```python showLineNumbers
 *   ...
 *   ```
 *   </Annotated>
 *
 * Two to four notes per snippet. Line numbers go stale if the code changes.
 */
export default function Annotated({notes, children}: {notes: NoteSpec[]; children: ReactNode}) {
  const rootRef = useRef<HTMLDivElement>(null);
  const noteRefs = useRef<(HTMLLIElement | null)[]>([]);
  const [layout, setLayout] = useState<Layout | null>(null);

  useLayoutEffect(() => {
    const root = rootRef.current;
    if (!root) return;

    const measure = () => {
      const lines = Array.from(root.querySelectorAll<HTMLElement>('.token-line'));
      if (!lines.length) return;
      const base = root.getBoundingClientRect().top;
      const first = lines[0].getBoundingClientRect();
      const lineH = first.height;
      // Lines do not wrap, so a line's position is first line + (n - 1) line heights.
      const lineY = notes.map((n) => first.top - base + (Math.min(n.line, lines.length) - 0.5) * lineH);

      // Nudge notes down so they never overlap, keeping the order of the lines.
      const order = notes.map((_, i) => i).sort((a, b) => lineY[a] - lineY[b]);
      const noteTop = new Array<number>(notes.length).fill(0);
      let floor = -Infinity;
      for (const i of order) {
        const wanted = lineY[i] - NOTE_LINE;
        noteTop[i] = Math.max(wanted, floor);
        floor = noteTop[i] + (noteRefs.current[i]?.offsetHeight ?? 0) + 6;
      }
      setLayout({lineY, noteTop});
    };

    measure();
    document.fonts?.ready.then(measure);
    const observer = new ResizeObserver(measure);
    observer.observe(root);
    return () => observer.disconnect();
  }, [notes]);

  // Hovering a note lights up its code line, and hovering an annotated line
  // lights up its note, so the reader can follow either way.
  const [active, setActive] = useState<number | null>(null);

  // One delegated listener on the block: the code lines are re-rendered after
  // hydration, so listeners on the line elements themselves would be lost.
  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const onOver = (e: MouseEvent) => {
      const line = (e.target as HTMLElement).closest?.('.token-line');
      if (!line || !root.contains(line)) return;
      const lines = Array.from(root.querySelectorAll('.token-line'));
      const i = notes.findIndex((n) => n.line - 1 === lines.indexOf(line));
      setActive(i === -1 ? null : i);
    };
    const onLeave = () => setActive(null);
    const code = root.firstElementChild as HTMLElement;
    code.addEventListener('mouseover', onOver);
    code.addEventListener('mouseleave', onLeave);
    return () => {
      code.removeEventListener('mouseover', onOver);
      code.removeEventListener('mouseleave', onLeave);
    };
  }, [notes]);

  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const lines = Array.from(root.querySelectorAll<HTMLElement>('.token-line'));
    lines.forEach((l) => l.classList.remove(styles.lineActive));
    if (active !== null) lines[notes[active].line - 1]?.classList.add(styles.lineActive);
  }, [active, notes]);

  const arrows = useMemo(
    () =>
      notes.map((n, i) => {
        if (!layout) return null;
        const dy = layout.lineY[i] - (layout.noteTop[i] + NOTE_LINE);
        const kind = n.arrow ?? (dy < -6 ? 'up' : dy > 6 ? 'down' : 'straight');
        const bend = kind === 'up' ? -10 : kind === 'down' ? 10 : 0;
        return {d: arrowPath(dy, bend, 11 + i * 3), dy};
      }),
    [layout, notes],
  );

  return (
    <div className={styles.frame}>
    <div ref={rootRef} className={styles.annotated}>
      <div className={styles.code}>{children}</div>

      <ol className={styles.notes}>
        {notes.map((n, i) => (
          <li
            key={i}
            ref={(el) => {
              noteRefs.current[i] = el;
            }}
            className={clsx(styles.note, active === i && styles.noteActive)}
            data-line={n.line}
            tabIndex={0}
            onMouseEnter={() => setActive(i)}
            onMouseLeave={() => setActive((a) => (a === i ? null : a))}
            onFocus={() => setActive(i)}
            onBlur={() => setActive((a) => (a === i ? null : a))}
            style={layout ? ({['--note-top' as string]: `${layout.noteTop[i]}px`} as React.CSSProperties) : undefined}>
            <span className={styles.srOnly}>Line {n.line}: </span>
            {n.text}
            {arrows[i] && (
              <svg
                className={styles.arrow}
                aria-hidden="true"
                focusable="false"
                width={ARROW_W}
                height={Math.abs(arrows[i]!.dy) + 16}
                style={{top: NOTE_LINE + Math.min(0, arrows[i]!.dy) - 8}}>
                <path d={arrows[i]!.d} />
              </svg>
            )}
          </li>
        ))}
      </ol>
    </div>
    </div>
  );
}
