import {useId, useState, type ReactNode} from 'react';
import clsx from 'clsx';
import styles from './styles.module.css';

/**
 * A minor aside written inline: `text.<Aside>note</Aside> more text`.
 * Wide screens: a numbered margin note. Narrow screens: tap the number to open it.
 * Hovering or focusing the number or the note lights up both, so the reader can
 * see which sentence a note belongs to.
 */
export default function Aside({children}: {children: ReactNode}): ReactNode {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(false);
  const on = () => setActive(true);
  const off = () => setActive(false);
  return (
    <span className={clsx(styles.aside, active && styles.active)}>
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
        id={id}
        role="note"
        className={clsx(styles.note, open && styles.open)}
        onMouseEnter={on}
        onMouseLeave={off}>
        {children}
      </span>
    </span>
  );
}
