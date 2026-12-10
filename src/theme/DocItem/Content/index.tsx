import type {ComponentProps, ReactNode} from 'react';
import {useDoc} from '@docusaurus/plugin-content-docs/client';
import DocItemContent from '@theme-original/DocItem/Content';
import PageFeedback from '@site/src/components/PageFeedback';

export default function DocItemContentWithFeedback(
  props: ComponentProps<typeof DocItemContent>,
): ReactNode {
  const {metadata, frontMatter} = useDoc();
  return (
    <>
      <DocItemContent {...props} />
      {frontMatter.slug !== '/' && !frontMatter.hide_reading_time && (
        <PageFeedback pageId={metadata.id} />
      )}
    </>
  );
}
