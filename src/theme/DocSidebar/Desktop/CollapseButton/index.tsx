import React, {useEffect, useRef, useState} from 'react';
import {createPortal} from 'react-dom';
import {translate} from '@docusaurus/Translate';
import IconArrow from '@theme/Icon/Arrow';
import styles from './styles.module.css';

export default function CollapseButton({onClick}: {onClick: () => void}) {
  const [collapsed, setCollapsed] = useState(false);
  const [mounted, setMounted] = useState(false);
  const [sidebarRight, setSidebarRight] = useState<number>();
  const [sidebarHovered, setSidebarHovered] = useState(false);

  useEffect(() => {
    setMounted(true);

    const sidebar = document.querySelector('.theme-doc-sidebar-container') as HTMLElement | null;
    if (!sidebar) return;

    const updateSidebar = () => {
      setCollapsed(sidebar.offsetWidth <= 30);
      setSidebarRight(sidebar.getBoundingClientRect().right - 1);
    };
    const onPointerEnter = () => setSidebarHovered(true);
    const onPointerLeave = () => setSidebarHovered(false);

    updateSidebar();
    const observer = new ResizeObserver(updateSidebar);
    observer.observe(sidebar);
    sidebar.addEventListener('pointerenter', onPointerEnter);
    sidebar.addEventListener('pointerleave', onPointerLeave);
    return () => {
      observer.disconnect();
      sidebar.removeEventListener('pointerenter', onPointerEnter);
      sidebar.removeEventListener('pointerleave', onPointerLeave);
    };
  }, []);

  if (!mounted) return null;

  // Hide when collapsed — ExpandButton takes over
  if (collapsed) return null;

  return createPortal(
    <button
      type="button"
      title={translate({
        id: 'theme.docs.sidebar.collapseButtonTitle',
        message: 'Collapse sidebar',
      })}
      aria-label={translate({
        id: 'theme.docs.sidebar.collapseButtonAriaLabel',
        message: 'Collapse sidebar',
      })}
      className={`${styles.collapseTab} ${sidebarHovered ? styles.sidebarHovered : ''}`}
      style={sidebarRight === undefined ? undefined : {left: `${sidebarRight}px`}}
      onClick={onClick}>
      <IconArrow className={styles.arrow} />
    </button>,
    document.body,
  );
}
