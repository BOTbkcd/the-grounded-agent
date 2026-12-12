import {useRef, type CSSProperties, type ReactNode} from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';
import styles from './styles.module.css';

type Props = {
  src: string;
  /** Required: describe what the image shows for readers who cannot see it. */
  alt: string;
  /** State the takeaway, not just what the image is. */
  caption: ReactNode;
  imageStyle?: CSSProperties;
};

/** An image or diagram in a frame, with a handwritten caption. */
export default function Figure({src, alt, caption, imageStyle}: Props): ReactNode {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const imageSrc = useBaseUrl(src);
  const zoomIconSrc = useBaseUrl('/img/zoom-in.svg');
  const closeIconSrc = useBaseUrl('/img/close.svg');

  return (
    <figure className={styles.figure}>
      <button
        className={styles.zoomButton}
        type="button"
        aria-label={`Zoom image: ${alt}`}
        onClick={() => dialogRef.current?.showModal()}>
        <img className={styles.zoomIcon} src={zoomIconSrc} alt="" />
      </button>
      <img
        className={styles.image}
        style={imageStyle}
        src={imageSrc}
        alt={alt}
        loading="lazy"
        onClick={() => dialogRef.current?.showModal()}
      />
      <dialog
        ref={dialogRef}
        className={styles.zoom}
        aria-label={alt}
        onClick={(event) => {
          if (event.target === event.currentTarget) dialogRef.current?.close();
        }}>
        <button
          className={styles.zoomClose}
          type="button"
          aria-label="Close enlarged image"
          onClick={() => dialogRef.current?.close()}>
          <img className={styles.closeIcon} src={closeIconSrc} alt="" />
        </button>
        <img className={styles.zoomImage} src={imageSrc} alt={alt} />
        <div className={styles.caption}>{caption}</div>
      </dialog>
      <figcaption className={styles.caption}>{caption}</figcaption>
    </figure>
  );
}
