import type {ReactNode} from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';
import styles from './styles.module.css';

type Props = {
  src: string;
  /** Required: describe what the image shows for readers who cannot see it. */
  alt: string;
  /** State the takeaway, not just what the image is. */
  caption: ReactNode;
};

/** An image or diagram in a frame, with a handwritten caption. */
export default function Figure({src, alt, caption}: Props): ReactNode {
  return (
    <figure className={styles.figure}>
      <img className={styles.image} src={useBaseUrl(src)} alt={alt} loading="lazy" />
      <figcaption className={styles.caption}>{caption}</figcaption>
    </figure>
  );
}
