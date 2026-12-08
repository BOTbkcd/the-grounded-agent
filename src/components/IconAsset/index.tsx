import type {CSSProperties, ReactNode} from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';

type Props = {
  file: string;
  width?: CSSProperties['width'];
  height?: CSSProperties['height'];
  color?: string;
  className?: string;
  style?: CSSProperties;
};

export default function IconAsset({
  file,
  width,
  height,
  color = 'currentColor',
  className,
  style,
}: Props): ReactNode {
  const src = useBaseUrl(`/img/${file}`);
  const mask = `url("${src}") center / contain no-repeat`;

  return (
    <span
      aria-hidden="true"
      className={className}
      style={{
        backgroundColor: color,
        display: 'inline-block',
        flexShrink: 0,
        height,
        mask,
        WebkitMask: mask,
        width,
        ...style,
      }}
    />
  );
}
