import type {ReactNode} from 'react';
import type {Props} from '@theme/Icon/Menu';
import IconAsset from '@site/src/components/IconAsset';

export default function IconMenu({
  width = 30,
  height = 30,
  className,
}: Props): ReactNode {
  return (
    <IconAsset
      file="menu.svg"
      width={width}
      height={height}
      className={className}
    />
  );
}
