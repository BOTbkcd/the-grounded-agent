import React, {useEffect, useRef, useState, useCallback} from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';
import styles from './styles.module.css';

type Heading = {id: string; text: string; level: 2 | 3};

export default function PageTOC(): React.ReactElement | null {
  const listIconUrl = useBaseUrl('/img/list.svg');
  const [headings, setHeadings] = useState<Heading[]>([]);
  const [open, setOpen] = useState(false);
  const [isScrolling, setIsScrolling] = useState(false);
  const [activeId, setActiveId] = useState<string>('');
  const popoverRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    let hideTimer: number | undefined;
    const handleScroll = () => {
      setIsScrolling(true);
      if (hideTimer !== undefined) window.clearTimeout(hideTimer);
      hideTimer = window.setTimeout(() => setIsScrolling(false), 2000);
    };
    window.addEventListener('scroll', handleScroll, {passive: true});
    if (window.scrollY > 0) handleScroll();
    return () => {
      window.removeEventListener('scroll', handleScroll);
      if (hideTimer !== undefined) window.clearTimeout(hideTimer);
    };
  }, []);

  // Collect headings from the article on mount (and after navigation).
  useEffect(() => {
    const article = document.querySelector('article');
    if (!article) return;
    const nodes = article.querySelectorAll('h2, h3');
    const items: Heading[] = [];
    nodes.forEach((node) => {
      const level = parseInt(node.tagName[1], 10) as 2 | 3;
      const id = node.id;
      const text = node.textContent ?? '';
      if (id) items.push({id, text, level});
    });
    setHeadings(items);
  }, []);

  // Track active heading via IntersectionObserver.
  useEffect(() => {
    if (headings.length === 0) return;
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.filter((e) => e.isIntersecting);
        if (visible.length > 0) {
          setActiveId(visible[0].target.id);
        }
      },
      {rootMargin: '-20% 0px -70% 0px'},
    );
    headings.forEach(({id}) => {
      const el = document.getElementById(id);
      if (el) observer.observe(el);
    });
    return () => observer.disconnect();
  }, [headings]);

  // Close popover on outside click.
  useEffect(() => {
    if (!open) return;
    const handler = (e: MouseEvent) => {
      if (
        popoverRef.current &&
        !popoverRef.current.contains(e.target as Node) &&
        !buttonRef.current?.contains(e.target as Node)
      ) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, [open]);

  // Close on Escape.
  useEffect(() => {
    if (!open) return;
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setOpen(false);
        buttonRef.current?.focus();
      }
    };
    document.addEventListener('keydown', handler);
    return () => document.removeEventListener('keydown', handler);
  }, [open]);

  const scrollTo = useCallback((id: string) => {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({behavior: 'smooth', block: 'start'});
    }
    setOpen(false);
  }, []);

  if (headings.length === 0) return null;

  return (
    <div className={`${styles.root} ${isScrolling || open ? styles.visible : ''}`}>
      <button
        ref={buttonRef}
        className={styles.trigger}
        aria-label="On this page"
        aria-expanded={open}
        aria-haspopup="listbox"
        onClick={() => setOpen((v) => !v)}
      >
        <img
          src={listIconUrl}
          alt=""
          aria-hidden="true"
          className={styles.icon}
          width="16"
          height="12"
        />
        <span className={styles.label}>On this page</span>
      </button>

      {open && (
        <div
          ref={popoverRef}
          role="listbox"
          aria-label="Page sections"
          className={styles.popover}>
          {headings.map(({id, text, level}) => (
            <button
              key={id}
              role="option"
              aria-selected={id === activeId}
              className={`${styles.item} ${level === 3 ? styles.indent : ''} ${id === activeId ? styles.active : ''}`}
              onClick={() => scrollTo(id)}>
              {text}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
