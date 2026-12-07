import {type ComponentProps, type ReactElement, type ReactNode} from 'react';
import clsx from 'clsx';
import DetailsGeneric from '@theme-original/Details';
import styles from './styles.module.css';

type DetailsProps = ComponentProps<'details'> & {summary?: ReactElement | string};

export default function Details(props: DetailsProps): ReactNode {
  return <DetailsGeneric {...props} className={clsx(styles.details, props.className)} />;
}
