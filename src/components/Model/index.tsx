import type {ReactNode} from 'react';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';

type Props = {name: 'chat' | 'judge' | 'embedding'};

/** Shows a model id from .env.example, so pages never hard-code one. */
export default function Model({name}: Props): ReactNode {
  const {siteConfig} = useDocusaurusContext();
  const models = siteConfig.customFields?.models as Record<string, string>;
  return <code>{models[name]}</code>;
}
