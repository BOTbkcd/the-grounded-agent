import {useEffect, useRef, type ReactNode} from 'react';
import Link from '@docusaurus/Link';
import useBaseUrl from '@docusaurus/useBaseUrl';
import rough from 'roughjs';
import {
  useSidebarBreadcrumbs,
  filterDocCardListItems,
  findFirstSidebarItemLink,
} from '@docusaurus/plugin-content-docs/client';
import type {PropSidebarItem} from '@docusaurus/plugin-content-docs';
import styles from './styles.module.css';

const SVG_NS = 'http://www.w3.org/2000/svg';
const generator = rough.generator();

function RoughOutline({
  color,
  seed,
}: {
  color: string;
  seed: number;
}): ReactNode {
  const svgRef = useRef<SVGSVGElement>(null);
  const lastSize = useRef<{w: number; h: number}>({w: 0, h: 0});

  useEffect(() => {
    const svg = svgRef.current;
    if (!svg) return;
    const card = svg.parentElement;
    if (!card) return;

    const draw = () => {
      const w = card.clientWidth;
      const h = card.clientHeight;
      if (w < 6 || h < 6) return;
      // Skip redraw if size hasn't actually changed (e.g. transform-only reflows)
      if (w === lastSize.current.w && h === lastSize.current.h) return;
      lastSize.current = {w, h};
      svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
      const shape = generator.rectangle(3, 3, w - 6, h - 6, {
        roughness: 1.4,
        strokeWidth: 1.1,
        seed,
      });
      svg.replaceChildren(
        ...generator.toPaths(shape).map(({d, strokeWidth: sw}) => {
          const path = document.createElementNS(SVG_NS, 'path');
          path.setAttribute('d', d);
          path.setAttribute('fill', 'none');
          path.setAttribute('stroke', color);
          path.setAttribute('stroke-width', `${sw}`);
          return path;
        }),
      );
    };

    draw();
    const ro = new ResizeObserver(draw);
    ro.observe(card);
    return () => ro.disconnect();
  }, [color, seed]);

  return (
    <svg ref={svgRef} className={styles.outline} aria-hidden="true" />
  );
}

interface ComingSoonItem {
  label: string;
  description?: string;
}

interface Props {
  comingSoon?: ComingSoonItem[];
}

function CategoryCard({
  item,
  iconSrc,
  index,
}: {
  item: PropSidebarItem & {type: 'category'};
  iconSrc: string;
  index: number;
}): ReactNode {
  const href = findFirstSidebarItemLink(item);
  if (!href) return null;
  const description =
    item.description ??
    `${(item as {items?: unknown[]}).items?.length ?? 0} items`;
  return (
    <Link
      href={href}
      className={`${styles.card} ${index % 2 === 0 ? styles.tiltLeft : styles.tiltRight}`}
    >
      <RoughOutline color="var(--paper-edge)" seed={index + 1} />
      <div className={styles.cardInner}>
        <div className={styles.cardTitle}>
          <img src={iconSrc} alt="" className={styles.icon} aria-hidden="true" />
          <span>{item.label}</span>
        </div>
        <p className={styles.cardDescription}>{description}</p>
      </div>
    </Link>
  );
}

function ComingSoonCard({
  item,
  iconSrc,
  index,
}: {
  item: ComingSoonItem;
  iconSrc: string;
  index: number;
}): ReactNode {
  return (
    <div
      className={`${styles.card} ${styles.comingSoon} ${index % 2 === 0 ? styles.tiltLeft : styles.tiltRight}`}
      aria-hidden="true"
    >
      <RoughOutline color="var(--paper-edge)" seed={index + 20} />
      <div className={styles.cardInner}>
        <div className={styles.cardTitle}>
          <img src={iconSrc} alt="" className={styles.icon} />
          <span>{item.label}</span>
          <span className={styles.badge}>soon</span>
        </div>
        {item.description && (
          <p className={styles.cardDescription}>{item.description}</p>
        )}
      </div>
    </div>
  );
}

export default function VolumeIndex({comingSoon = []}: Props): ReactNode {
  const iconSrc = useBaseUrl('/img/tree-2.svg');
  const breadcrumbs = useSidebarBreadcrumbs();
  const deepest = breadcrumbs?.slice(-1)[0];
  const rawItems: PropSidebarItem[] = deepest?.items ?? [];
  const items = filterDocCardListItems(rawItems).filter(
    (item) => item.type === 'category',
  );

  return (
    <div className={styles.grid}>
      {items.map((item, i) => (
        <CategoryCard
          key={i}
          item={item as PropSidebarItem & {type: 'category'}}
          iconSrc={iconSrc}
          index={i}
        />
      ))}
      {comingSoon.map((item, i) => (
        <ComingSoonCard
          key={`cs-${i}`}
          item={item}
          iconSrc={iconSrc}
          index={items.length + i}
        />
      ))}
    </div>
  );
}
