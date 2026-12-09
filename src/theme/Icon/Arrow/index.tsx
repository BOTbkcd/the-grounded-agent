import type {ReactNode} from 'react';
import type {Props} from '@theme/Icon/Arrow';
import IconAsset from '@site/src/components/IconAsset';

export default function IconArrow({
  width = 16,
  height = 15,
  color,
  className,
  style,
}: Props): ReactNode {
  return (
    <IconAsset
      file="chevrons-right.svg"
      width={width}
      height={height}
      color={color}
      className={className}
      style={style}
    />
  );
}
