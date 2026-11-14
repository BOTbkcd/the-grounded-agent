import {useEffect, useId, useRef, type ReactNode} from 'react';
import {line, rectangle, ellipse} from 'roughjs/bin/renderer';
import type {ResolvedOptions, OpSet} from 'roughjs/bin/core';
import {randomSeed} from 'roughjs/bin/math';
import styles from './styles.module.css';

// ─── Types ────────────────────────────────────────────────────────────────────

type Kind = 'highlight' | 'underline' | 'circle' | 'box' | 'strike';
type ColorName = 'yellow' | 'red' | 'blue' | 'green';

export type AnnotationProps = {
  children: ReactNode;
  color?: ColorName;
  strokeWidth?: number;
  /** Static by default. Set to draw the mark once, when it reaches the reading line. */
  animate?: boolean;
  animationDuration?: number;
  /** roughjs seed — stable across re-renders if set. */
  seed?: number;
};

const DEFAULT_COLOR: Record<Kind, ColorName> = {
  highlight: 'yellow',
  underline: 'blue',
  circle: 'red',
  box: 'blue',
  strike: 'red',
};

const COLOR_VAR: Record<ColorName, string> = {
  yellow: 'var(--annot-yellow)',
  red:    'var(--annot-red)',
  blue:   'var(--annot-blue)',
  green:  'var(--annot-green)',
};

const HIGHLIGHT_COLOR_VAR: Record<ColorName, string> = {
  yellow: 'var(--annot-highlight-yellow)',
  red:    'var(--annot-highlight-red)',
  blue:   'var(--annot-highlight-blue)',
  green:  'var(--annot-highlight-green)',
};

const SVG_NS = 'http://www.w3.org/2000/svg';

// ─── Keyframe (injected once) ─────────────────────────────────────────────────

function ensureKeyframe() {
  if (typeof document === 'undefined') return;
  if ((window as any).__annot_kf) return;
  (window as any).__annot_kf = true;
  const s = document.createElement('style');
  s.textContent = `@keyframes annot-draw { to { stroke-dashoffset: 0; } }`;
  document.head.appendChild(s);
}

// ─── Rough options (ported from rough-notation) ───────────────────────────────

function getOptions(type: 'highlight' | 'single' | 'double', seed: number): ResolvedOptions {
  return {
    maxRandomnessOffset: type === 'highlight' ? 1 : 2,
    roughness: type === 'highlight' ? 1 : 1.5,
    bowing: 1,
    stroke: '#000',
    strokeWidth: 1.5,
    curveTightness: 0,
    curveFitting: 0.95,
    curveStepCount: 9,
    fillStyle: 'hachure',
    fillWeight: -1,
    hachureAngle: -41,
    hachureGap: -1,
    dashOffset: -1,
    dashGap: -1,
    zigzagOffset: -1,
    combineNestedSvgPaths: false,
    disableMultiStroke: type !== 'double',
    disableMultiStrokeFill: false,
    seed,
  };
}

// ─── OpSet → SVG path strings (ported from rough-notation) ───────────────────

function opsToPath(opList: OpSet[]): string[] {
  const paths: string[] = [];
  for (const drawing of opList) {
    let path = '';
    for (const item of drawing.ops) {
      const d = item.data;
      switch (item.op) {
        case 'move':
          if (path.trim()) paths.push(path.trim());
          path = `M${d[0]} ${d[1]} `;
          break;
        case 'bcurveTo':
          path += `C${d[0]} ${d[1]}, ${d[2]} ${d[3]}, ${d[4]} ${d[5]} `;
          break;
        case 'lineTo':
          path += `L${d[0]} ${d[1]} `;
          break;
      }
    }
    if (path.trim()) paths.push(path.trim());
  }
  return paths;
}

// ─── Render one rect into the SVG (ported from rough-notation render.ts) ─────

type Rect = {x: number; y: number; w: number; h: number};

function renderRect(
  svg: SVGSVGElement,
  rect: Rect,
  kind: Kind,
  color: string,
  strokeWidthProp: number,
  animate: boolean,
  animationDuration: number,
  groupDelay: number,
  seed: number,
) {
  const opList: OpSet[] = [];
  const o = getOptions('single', seed);
  const pad = 4;
  let strokeWidth = strokeWidthProp;
  const iterations = kind === 'highlight' ? 1 : 2;

  switch (kind) {
    case 'highlight': {
      const ho = getOptions('highlight', seed);
      strokeWidth = rect.h * 0.95;
      const y = rect.y + rect.h / 2;
      for (let i = 0; i < iterations; i++) {
        opList.push(i % 2
          ? line(rect.x + rect.w, y, rect.x, y, ho)
          : line(rect.x, y, rect.x + rect.w, y, ho));
      }
      break;
    }
    case 'underline': {
      const y = rect.y + rect.h + pad;
      for (let i = 0; i < iterations; i++) {
        opList.push(i % 2
          ? line(rect.x + rect.w, y, rect.x, y, o)
          : line(rect.x, y, rect.x + rect.w, y, o));
      }
      break;
    }
    case 'strike': {
      const y = rect.y + rect.h / 1.7;
      for (let i = 0; i < iterations; i++) {
        opList.push(i % 2
          ? line(rect.x + rect.w, y, rect.x, y, o)
          : line(rect.x, y, rect.x + rect.w, y, o));
      }
      break;
    }
    case 'box': {
      const pad = 2;
      const x = rect.x - pad;
      const y = rect.y - pad;
      const w = rect.w + pad * 2;
      const h = rect.h + pad * 2;
      for (let i = 0; i < iterations; i++) opList.push(rectangle(x, y, w, h, o));
      break;
    }
    case 'circle': {
      const dbl = getOptions('double', seed);
      const w = rect.w + pad * 2;
      const h = rect.h + pad * 2;
      const cx = rect.x - pad + w / 2;
      const cy = rect.y - pad + h / 2;
      opList.push(ellipse(cx, cy, w, h, dbl));
      opList.push(ellipse(cx, cy, w, h, o));
      break;
    }
  }

  if (!opList.length) return;

  const pathStrings = opsToPath(opList);
  const pathEls: SVGPathElement[] = [];
  const lengths: number[] = [];
  let totalLength = 0;

  for (const d of pathStrings) {
    const path = document.createElementNS(SVG_NS, 'path');
    path.setAttribute('d', d);
    path.setAttribute('fill', 'none');
    path.setAttribute('stroke', color);
    path.setAttribute('stroke-width', `${strokeWidth}`);
    if (kind === 'highlight') path.setAttribute('stroke-linecap', 'butt');
    svg.appendChild(path);
    pathEls.push(path);
    if (animate) {
      const len = path.getTotalLength();
      lengths.push(len);
      totalLength += len;
    }
  }

  if (animate && totalLength > 0) {
    let durationOffset = 0;
    pathEls.forEach((path, i) => {
      const len = lengths[i];
      const duration = animationDuration * (len / totalLength);
      const delay = groupDelay + durationOffset;
      path.style.strokeDasharray = `${len}`;
      path.style.strokeDashoffset = `${len}`;
      path.style.animation = `annot-draw ${duration}ms ease-out ${delay}ms forwards`;
      durationOffset += duration;
    });
  }
}

// ─── React component ──────────────────────────────────────────────────────────

function RoughMark({
  kind, children, color,
  strokeWidth = 2, animate = false, animationDuration = 400, seed,
}: AnnotationProps & {kind: Kind}) {
  const wrapRef = useRef<HTMLSpanElement>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const shownRef = useRef(false);
  const resolvedSeed = useRef(seed ?? randomSeed()).current;
  const colorName = color ?? DEFAULT_COLOR[kind];
  const isHighlight = kind === 'highlight';
  const colorValue = isHighlight ? HIGHLIGHT_COLOR_VAR[colorName] : COLOR_VAR[colorName];

  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const willAnimate = animate && !reduced;

    // ── 1. Create the SVG and insert it adjacent to the span ──────────────────
    const svg = document.createElementNS(SVG_NS, 'svg') as SVGSVGElement;
    svg.setAttribute('aria-hidden', 'true');
    svg.style.position = 'absolute';
    svg.style.top = '0';
    svg.style.left = '0';
    svg.style.overflow = 'visible';
    svg.style.pointerEvents = 'none';
    svg.style.width = '100px';
    svg.style.height = '100px';

    // The SVG lives inside the marked span (which is position: relative), so it
    // moves with the text when anything above it shifts after drawing.
    if (isHighlight) svg.style.mixBlendMode = 'screen';
    el.insertBefore(svg, el.firstChild);
    svgRef.current = svg;

    // ── 2. Draw helper (SVG is guaranteed to exist here) ──────────────────────
    const draw = (withAnimation: boolean) => {
      while (svg.lastChild) svg.removeChild(svg.lastChild);
      const svgBounds = svg.getBoundingClientRect();
      const rects = Array.from(el.getClientRects())
        .map((r) => ({x: r.left - svgBounds.left, y: r.top - svgBounds.top, w: r.width, h: r.height}))
        .filter((r) => r.w > 0 && r.h > 0);
      if (!rects.length) return;
      if (withAnimation) ensureKeyframe();
      const totalWidth = rects.reduce((s, r) => s + r.w, 0);
      let delay = 0;
      for (const rect of rects) {
        const rectDuration = withAnimation ? animationDuration * (rect.w / totalWidth) : 0;
        renderRect(svg, rect, kind, colorValue, strokeWidth, withAnimation, rectDuration, delay, resolvedSeed);
        delay += rectDuration;
      }
    };

    // ── 3. Defer layout redraws until the last stroke finishes ────────────────
    let animating = false;
    let needsRedraw = false;
    let disposed = false;
    let raf = 0;
    let io: IntersectionObserver | undefined;

    const redraw = () => {
      if (disposed || !shownRef.current) return;
      if (animating) {
        needsRedraw = true;
        return;
      }
      draw(false);
    };
    const finishAnimation = (event: AnimationEvent) => {
      if (event.animationName !== 'annot-draw' || event.target !== svg.lastChild) return;
      animating = false;
      if (needsRedraw) {
        needsRedraw = false;
        redraw();
      }
    };
    svg.addEventListener('animationend', finishAnimation);

    // ResizeObserver never fires for inline elements, so watch the enclosing
    // block: when it changes width, the text may wrap differently.
    const ro = new ResizeObserver(redraw);
    ro.observe(el.closest('p, li, h1, h2, h3, h4, td, figcaption, div') ?? document.body);
    document.fonts?.ready.then(redraw);

    const cleanup = () => {
      disposed = true;
      cancelAnimationFrame(raf);
      io?.disconnect();
      ro.disconnect();
      svg.removeEventListener('animationend', finishAnimation);
      svg.remove();
      svgRef.current = null;
    };

    // ── 4. Draw immediately if animation is disabled or has already played ──
    if (!willAnimate || shownRef.current) {
      raf = requestAnimationFrame(() => {
        draw(false);
        shownRef.current = true;
      });
      return cleanup;
    }

    // ── 5. Animate once when the annotation enters the viewport ──────────────
    io = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting || shownRef.current || disposed) return;
        io?.disconnect();
        raf = requestAnimationFrame(() => {
          animating = true;
          shownRef.current = true;
          draw(true);
        });
      },
      // Fire when the mark reaches about 40% from the top of the screen, where
      // people read, so it draws as they reach it instead of in the corner of
      // their eye.
      {threshold: 0, rootMargin: '0px 0px -60% 0px'},
    );
    io.observe(el);

    return cleanup;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [animate, animationDuration, kind, colorValue, strokeWidth]);

  return (
    <span ref={wrapRef} className={styles.mark}>
      {children}
    </span>
  );
}

export const Highlight    = (p: AnnotationProps) => <RoughMark kind="highlight" {...p} />;
export const Underline    = (p: AnnotationProps) => <RoughMark kind="underline" {...p} />;
export const Circle       = (p: AnnotationProps) => <RoughMark kind="circle"    {...p} />;
export const Box          = (p: AnnotationProps) => <RoughMark kind="box"       {...p} />;
export const StrikeThrough = (p: AnnotationProps) => <RoughMark kind="strike"  {...p} />;
