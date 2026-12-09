import MDXComponents from '@theme-original/MDXComponents';
import type {ComponentProps} from 'react';
import Model from '@site/src/components/Model';
import {Highlight, Underline, Box, StrikeThrough} from '@site/src/components/Annotation';
import Aside from '@site/src/components/Aside';
import Note from '@site/src/components/Note';
import Figure from '@site/src/components/Figure';
import StepFigure from '@site/src/components/StepFigure';
import Tokens from '@site/src/components/Tokens';
import {Questions, Q} from '@site/src/components/Questions';
import Annotated from '@site/src/components/Annotated';
import VolumeIndex from '@site/src/components/VolumeIndex';
import CodeBlock from '@theme/CodeBlock';

function H1({children, ...props}: ComponentProps<'h1'>) {
  return (
    <h1 {...props}>
      <Underline animate animationDuration={700}>
        {children}
      </Underline>
    </h1>
  );
}

// Components registered here are available in every page without an import.
export default {
  ...MDXComponents,
  h1: H1,
  Model,
  Highlight,
  Underline,
  Box,
  StrikeThrough,
  Aside,
  Note,
  Figure,
  StepFigure,
  Tokens,
  Questions,
  Q,
  Annotated,
  VolumeIndex,
  CodeBlock,
};
