# The Grounded Agent: A Practical Guide to RAG and Agentic AI

Teams often treat adding a RAG pipeline or an agent as just a small add-on. This book shows what it actually takes to run reliably, where happy-path tests fall short, and how to trace & measure what happens under the hood.

I am writing it incrementally and in public. Each page explains one idea in plain words, pairs it with a small working example, and states what I would use, what I would skip, and why. If you can read Python and call an HTTP API, you have what you need to follow along.

**Read it here: [https://botbkcd.github.io/the-grounded-agent/](https://botbkcd.github.io/the-grounded-agent/)**

<p align="center">
  <img src="static/img/intro/growing-system.svg" alt="A diagram of one system growing across three volumes. Your code calls a model and leaves traces you can score. Then it searches an index and hands matching chunks to the model. Finally the model gets tools and decides whether to search again." width="760">
</p>

<p align="center"><em>One small system, three volumes: a model call you can measure, then retrieval, then a model that decides what to do next.</em></p>

## Inside a lesson

Along with prose and code, lessons use a few recurring blocks to separate edge cases, context, and diagrams from the main thread:

**Pause and think.** A question up front to test what you expect before the answer is shown.

<img src="static/img/readme/book-pause-and-think.png" alt="A card tagged 'pause and think' that asks what a model answers about a page it has never seen, opened to show the answer." width="620">

**Margin notes.** Extra bit of context (some history, a side term, or a rough number) rigth next  to the line it refers to.

<img src="static/img/readme/book-margin-note.png" alt="A paragraph about closed and open-weight models with a numbered handwritten note in the right margin explaining what weights are." width="760">

**Annotated code.** Tricky code snippets get pointers next to the lines that matter; every snippet comes from a tested file.

<img src="static/img/readme/book-annotated-code.png" alt="A Python snippet that builds a chat history and calls a chat model, with a handwritten note beside the last line explaining that it sends the whole list and returns one message." width="760">

**Pitfalls.** What breaks in practice, and how to spot it early.

<img src="static/img/readme/book-pitfall-note.png" alt="A callout tagged 'pitfall' warning that vectors from different embedding models cannot be compared, with the key sentence underlined." width="620">

**Step-through diagrams.** A pipeline or loop you can click through one step at a time.

<img src="static/img/readme/book-step-figure.png" alt="A hand-drawn diagram with a Step through button under it." width="620">

**But wait…** Follow-up questions tucked into cards at the end of a section.

<img src="static/img/readme/book-but-wait.png" alt="A list of collapsed question cards under a 'But wait' heading, the first one opened to show its answer." width="620">

There's a lot more that isn't shown here: math callouts, design notes in the margin, program outputs, and collapsible blocks for longer code..

## Real runs, real traces

The examples run, and you can inspect every step. Volume 1 shows how to trace every LLM call with [Langfuse](https://langfuse.com/), so you can see what your code actually sent and received.

<p align="center">
  <img src="static/img/readme/langfuse-agent-trace.png" alt="Langfuse trace tree for an agent that searches a handbook twice; the second search uses the first result to find a cross-referenced policy." width="760">
</p>


## What's in it

| Volume | Covers |
|---|---|
| 1.&nbsp;Foundations | How LLM calls behave and how to measure an LLM system |
| 2.&nbsp;RAG | Parsing, chunking, retrieval, reranking, query techniques, generation and retrieval evaluation |
| 3.&nbsp;Agents | Workflows and agents, tools, memory, human approval, agentic RAG, security and reliability |


Chapter numbers and exact experiments can shift as lessons are tested and merged. Check the site navigation for the current ordering.


## Found something?

Spot a mistake, a broken snippet, or a missing topic? Open an issue. I would rather hear about a rough edge than have you quietly abandon a page. If you want to submit a fix yourself, [CONTRIBUTING.md](./CONTRIBUTING.md) walks through the process.
