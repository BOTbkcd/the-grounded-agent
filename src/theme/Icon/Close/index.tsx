import type {ReactNode} from 'react';
import type {Props} from '@theme/Icon/Close';
import IconAsset from '@site/src/components/IconAsset';

export default function IconClose({
  width = 21,
  height = 21,
  color,
  className,
}: Props): ReactNode {
  return (
    <IconAsset
      file="close.svg"
      width={width}
      height={height}
      color={color}
      className={className}
    />
  );
}
