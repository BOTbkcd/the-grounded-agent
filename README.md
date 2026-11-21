# The Grounded Agent: A Practical Guide to RAG and Agentic AI

An open-source book on building RAG systems and agents. Each page says what I'd
use and when, and the reasons come from real runs on the same data and models.

Read it: https://BOTbkcd.github.io/the-grounded-agent/

Spotted a mistake or want a topic covered? Open an issue. See
[CONTRIBUTING.md](./CONTRIBUTING.md) if you want to send a change.

## Layout
- `docs/` the book
- `grounded/` shared Python code (config, data loading, embedding cache)
- `snippets/` tested code shown in the pages
- `experiments/` scripts behind each measured claim
- `data/` the RepliQA split and the model versions file
- `plugins/` the code-import plugin for the site

## Run the code

Everything runs locally. You need Python 3.12, [uv](https://docs.astral.sh/uv/getting-started/installation/),
and accounts for three services:

- [OpenAI](https://platform.openai.com/api-keys), with billing enabled. The
  experiments are cheap, but not free.
- [Qdrant Cloud](https://qdrant.tech/documentation/cloud/create-cluster/). A free
  cluster is enough.
- [Langfuse Cloud](https://langfuse.com/docs/get-started). One project.

```bash
git clone https://github.com/BOTbkcd/the-grounded-agent
cd the-grounded-agent
uv sync
cp .env.example .env
```

Fill in `.env`, then check it:

```bash
uv run check-setup
```

The check tests each service and each configured model, and lists every failure
instead of stopping at the first.

All measured results use the models set in `.env.example`, so numbers stay
comparable between pages. Set the same variable in `.env` to override one for
your own runs.

The corpus is one split of RepliQA, already in `data/repliqa/`; see
[data/NOTICE](./data/NOTICE). To rebuild it from the source at the pinned
revision, run `uv run fetch-data`.

## Run the site locally
```bash
pnpm install
pnpm start
```
