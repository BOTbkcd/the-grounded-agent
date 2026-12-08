import type {ReactNode} from 'react';
import type {Props} from '@theme/Icon/Home';
import IconAsset from '@site/src/components/IconAsset';

export default function IconHome({
  width,
  height,
  color,
  className,
}: Props): ReactNode {
  return (
    <IconAsset
      file="home.svg"
      width={width}
      height={height}
      color={color}
      className={className}
    />
  );
}
