import {themes as prismThemes} from 'prism-react-renderer';
import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';
import fs from 'node:fs';
import remarkCodeFile from './plugins/remark-code-file.mjs';
import remarkCodeDefaults from './plugins/remark-code-defaults.mjs';

// This runs in Node.js - Don't use client-side code here (browser APIs, JSX...)

// TODO: replace these two with your GitHub username and repo name.
const GITHUB_USER = 'BOTbkcd';
const REPO_NAME = 'the-grounded-agent';

// Model names come from .env.example, the same file the Python code reads.
const envDefaults = Object.fromEntries(
  fs
    .readFileSync('./.env.example', 'utf8')
    .split('\n')
    .map((line) => /^([A-Z_]+)=(.*)$/.exec(line))
    .filter((m): m is RegExpExecArray => m !== null)
    .map((m) => [m[1], m[2]]),
);

const config: Config = {
  title: 'The Grounded Agent',
  tagline: 'A Practical Guide to RAG and Agentic AI',
  favicon: 'img/favicon.ico',

  // Future flags, see https://docusaurus.io/docs/api/docusaurus-config#future
  customFields: {
    models: {
      chat: envDefaults.CHAT_MODEL,
      judge: envDefaults.JUDGE_MODEL,
      embedding: envDefaults.EMBEDDING_MODEL,
    },
  },

  future: {
    v4: true, // Improve compatibility with the upcoming Docusaurus v4
  },

  url: `https://${GITHUB_USER}.github.io`,
  // GitHub Pages serves project sites under /<repo-name>/
  baseUrl: `/${REPO_NAME}/`,

  organizationName: GITHUB_USER,
  projectName: REPO_NAME,

  onBrokenLinks: 'throw',

  i18n: {
    defaultLocale: 'en',
    locales: ['en'],
  },

  presets: [
    [
      'classic',
      {
        docs: {
          // The book is the site: serve docs at the root instead of /docs.
          routeBasePath: '/',
          sidebarPath: './sidebars.ts',
          // ```python file=path/from/repo/root#region pulls code from tested files;
          // then every code block gets line numbers and a language.
          remarkPlugins: [[remarkCodeFile, {root: process.cwd()}], remarkCodeDefaults],
          // The site lives at the repo root.
          editUrl: `https://github.com/${GITHUB_USER}/${REPO_NAME}/tree/main/`,
          // Needs git history, so only on CI (the deploy workflow fetches full history).
          showLastUpdateTime: Boolean(process.env.CI),
        },
        blog: false,
        theme: {
          customCss: './src/css/custom.css',
        },
      } satisfies Preset.Options,
    ],
  ],

  themeConfig: {
    image: 'img/docusaurus-social-card.jpg',
    // Dark theme, no toggle. Every color is a CSS variable.
    colorMode: {
      defaultMode: 'dark',
      disableSwitch: true,
      respectPrefersColorScheme: false,
    },
    navbar: {
      title: 'The Grounded Agent',
      logo: {
        alt: 'The Grounded Agent logo',
        src: 'img/logo.svg',
      },
      items: [
        {
          type: 'docSidebar',
          sidebarId: 'bookSidebar',
          position: 'left',
          label: 'Book',
        },
        {
          href: `https://github.com/${GITHUB_USER}/${REPO_NAME}`,
          label: 'GitHub',
          position: 'right',
        },
      ],
    },
    footer: {
      style: 'dark',
      links: [
        {
          title: 'Book',
          items: [
            {label: 'Introduction', to: '/'},
            {label: 'Volume 1: Foundations', to: '/foundations'},
            {label: 'Volume 2: RAG', to: '/rag'},
            {label: 'Volume 3: Agents', to: '/agents'},
            {
              label: 'Run the code',
              href: `https://github.com/${GITHUB_USER}/${REPO_NAME}#run-the-code`,
            },
          ],
        },
        {
          title: 'Community',
          items: [
            {
              label: 'Request a topic',
              href: `https://github.com/${GITHUB_USER}/${REPO_NAME}/issues/new/choose`,
            },
            {
              label: 'Contribute',
              href: `https://github.com/${GITHUB_USER}/${REPO_NAME}/blob/main/CONTRIBUTING.md`,
            },
          ],
        },
        {
          title: 'More',
          items: [
            {
              label: 'GitHub',
              href: `https://github.com/${GITHUB_USER}/${REPO_NAME}`,
            },
          ],
        },
      ],
      copyright: `Copyright © ${new Date().getFullYear()} The Grounded Agent. Built with Docusaurus.`,
    },
    prism: {
      theme: prismThemes.vsDark,
      darkTheme: prismThemes.vsDark,
      additionalLanguages: ['bash', 'python', 'json', 'yaml'],
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
