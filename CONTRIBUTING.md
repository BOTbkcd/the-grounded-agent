# Contributing

Corrections, fixes and topic suggestions are welcome.

- Found a mistake or broken code? Open an issue.
- Want a topic covered? Open an issue and say what you'd like to learn.
- Want to write or fix something yourself? Send a pull request. For anything
  big, open an issue first so we can agree on the approach.

## Layout

- `docs/` the book
- `grounded/` shared Python code (config, model names, embedding cache)
- `snippets/` tested code shown in the pages
- `experiments/` scripts behind each measured result, which you can rerun
- `plugins/` the code-import plugin for the site

A topic lives in `docs/<part>/` and, if it has code, a runnable example in
`experiments/<topic>/` or `snippets/<topic>/` with pinned dependencies.

## Running things

To run the site locally:

```bash
pnpm install
pnpm start
```

Please run the example before submitting it, and run `pnpm build` to check the site
still builds.
