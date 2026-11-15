"""How many tokens are in the book's corpus? No API calls: tokens are counted locally.

Run: uv run python -m experiments.foundations.tokens_in_repliqa

Counts tokens for every RepliQA document, question and answer with the tokenizer of
the book's chat model, plus a few sample texts split into tokens for the page. Writes
experiments/results/foundations/tokens_in_repliqa.json with the run date and versions;
the page reads its numbers from that file.
"""

import json
import statistics
from datetime import date
from importlib.metadata import version

import tiktoken

from grounded.config import ROOT
from grounded.data import SPLIT, load_documents, load_questions
from grounded.models import model

OUT = ROOT / "experiments" / "results" / "foundations" / "tokens_in_repliqa.json"

# Short texts shown split into tokens on the page.
SAMPLES = {
    "order": "Hi, my order number is 4471.",
    "code": "reply = client.responses.create(model=\"gpt-5-mini\")",
}


def summary(counts: list[int]) -> dict:
    q = statistics.quantiles(counts, n=10)
    return {
        "count": len(counts),
        "median": round(statistics.median(counts)),
        "p90": round(q[-1]),
        "max": max(counts),
        "total": sum(counts),
    }


def run() -> dict:
    chat_model = model("chat").id
    enc = tiktoken.encoding_for_model(chat_model)
    docs = load_documents()
    questions = load_questions()

    doc_tokens = [len(enc.encode(d["text"])) for d in docs]
    doc_words = [len(d["text"].split()) for d in docs]
    samples = {}
    for key, text in SAMPLES.items():
        ids = enc.encode(text)
        samples[key] = {
            "text": text,
            "ids": ids,
            "pieces": [enc.decode([i]) for i in ids],
            "chars": len(text),
        }

    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "tiktoken": version("tiktoken"),
            "encoding": enc.name,
            "model": chat_model,
            "split": SPLIT,
        },
        "documents": summary(doc_tokens),
        "tokens_per_word": round(sum(doc_tokens) / sum(doc_words), 2),
        "questions": summary([len(enc.encode(q["question"])) for q in questions]),
        "answers": summary([len(enc.encode(q["answer"])) for q in questions]),
        "samples": samples,
    }


def main() -> None:
    result = run()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    d = result["documents"]
    print(f"{d['count']} documents: median {d['median']} tokens, p90 {d['p90']}, "
          f"longest {d['max']}, all together {d['total']:,}")
    print(f"{result['tokens_per_word']} tokens per word")
    for key, s in result["samples"].items():
        print(f"{key}: {len(s['ids'])} tokens for {s['chars']} characters: {s['pieces']}")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
