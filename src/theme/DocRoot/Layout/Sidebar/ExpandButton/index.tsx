import React from 'react';
import {translate} from '@docusaurus/Translate';
import IconArrow from '@theme/Icon/Arrow';
import styles from './styles.module.css';

export default function ExpandButton({toggleSidebar}: {toggleSidebar: () => void}) {
  return (
    <button
      type="button"
      title={translate({
        id: 'theme.docs.sidebar.expandButtonTitle',
        message: 'Expand sidebar',
      })}
      aria-label={translate({
        id: 'theme.docs.sidebar.expandButtonAriaLabel',
        message: 'Expand sidebar',
      })}
      className={styles.expandTab}
      onClick={toggleSidebar}>
      <IconArrow className={styles.arrow} />
    </button>
  );
}
