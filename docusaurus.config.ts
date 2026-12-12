import {themes as prismThemes} from 'prism-react-renderer';
import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';
import fs from 'node:fs';
import remarkCodeFile from './plugins/remark-code-file.mjs';
import remarkCodeDefaults from './plugins/remark-code-defaults.mjs';
import remarkReadingTime from './plugins/remark-reading-time.mjs';

// This runs in Node.js - Don't use client-side code here (browser APIs, JSX...)

// TODO: replace these two with your GitHub username and repo name.
const GITHUB_USER = 'botbkcd';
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
    pageFeedback: {
      apiUrl: process.env.FEEDBACK_API_URL ?? '',
      turnstileSiteKey: process.env.TURNSTILE_SITE_KEY ?? '',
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
          sidebarItemsGenerator: async ({
            defaultSidebarItemsGenerator,
            ...args
          }) => {
            const items = await defaultSidebarItemsGenerator(args);
            const linkedDocIds = new Set(
              Object.values(args.categoriesMetadata).flatMap((category) =>
                category.link?.type === 'doc' ? [category.link.id] : [],
              ),
            );
            const restoreLinkedDocs = (sidebarItems: typeof items) => {
              for (const item of sidebarItems) {
                if (item.type !== 'category') {
                  continue;
                }
                if (
                  item.link?.type === 'doc' &&
                  linkedDocIds.has(item.link.id)
                ) {
                  // Keep the child link visible without adding a duplicate pagination entry.
                  item.items.unshift({type: 'ref', id: item.link.id});
                }
                restoreLinkedDocs(item.items);
              }
            };
            restoreLinkedDocs(items);
            return items;
          },
          // ```python file=path/from/repo/root#region pulls code from tested files;
          // then every code block gets line numbers and a language.
          remarkPlugins: [
            [remarkCodeFile, {root: process.cwd()}],
            remarkCodeDefaults,
            remarkReadingTime,
          ],
          // The site lives at the repo root.
          editUrl: undefined,
          showLastUpdateTime: false,
        },
        blog: false,
        gtag: {
          trackingID: 'G-ZZE7EYDXJS',
        },
        theme: {
          customCss: './src/css/custom.css',
        },
      } satisfies Preset.Options,
    ],
  ],

  plugins: ['docusaurus-plugin-llms'],

  themes: [
    [
      require.resolve('@easyops-cn/docusaurus-search-local'),
      {hashed: true, docsRouteBasePath: '/'},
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
    docs: {
      sidebar: {
        hideable: false,
        autoCollapseCategories: true,
      },
    },
    navbar: {
      title: 'The Grounded Agent',
      logo: {
        alt: 'The Grounded Agent logo',
        src: 'img/logo.svg',
      },
      items: [
        {
          type: 'html',
          position: 'right',
          value: `<a class="navbar__link navbar-github-link" href="https://github.com/${GITHUB_USER}/${REPO_NAME}" aria-label="GitHub"><img src="/${REPO_NAME}/img/github.svg" alt="" /></a>`,
        },
      ],
    },
    footer: {
      style: 'dark',
      links: [
        {
          href: `https://github.com/${GITHUB_USER}/${REPO_NAME}`,
          label: 'GitHub',
        },
        {
          href: `https://github.com/${GITHUB_USER}/${REPO_NAME}/issues/new/choose`,
          label: 'Request a topic',
        },
        {
          href: `https://github.com/${GITHUB_USER}/${REPO_NAME}/blob/main/CONTRIBUTING.md`,
          label: 'Contribute',
        },
      ],
    },
    prism: {
      theme: prismThemes.vsDark,
      darkTheme: prismThemes.vsDark,
      additionalLanguages: ['bash', 'python', 'json', 'yaml'],
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
