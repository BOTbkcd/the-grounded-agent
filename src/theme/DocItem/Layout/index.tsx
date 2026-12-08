import React from 'react';
import DocItemLayout from '@theme-original/DocItem/Layout';
import type {Props} from '@theme/DocItem/Layout';
import PageTOC from '@site/src/components/PageTOC';

export default function DocItemLayoutWrapper(props: Props): React.ReactElement {
  return (
    <>
      <PageTOC />
      <DocItemLayout {...props} />
    </>
  );
}
