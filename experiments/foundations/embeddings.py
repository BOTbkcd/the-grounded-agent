"""Record the example outputs on the embeddings page.

Not an experiment: a handful of embedding calls whose outputs the page quotes. Each one
uses the function the page shows. Writes experiments/results/foundations/embeddings.json
with the run date and versions.

Run: uv run python -m experiments.foundations.embeddings
Needs OPENAI_API_KEY. Makes about 12 small embedding calls.
"""

import json
from datetime import date
from importlib.metadata import version

import numpy as np
from openai import OpenAI

from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.embeddings import (
    cosine,
    docs,
    embed_question,
    look_alikes,
    other_model,
    question,
    score_docs,
    shared_words,
    three_measures,
)

OUT = ROOT / "experiments" / "results" / "foundations" / "embeddings.json"


def run(client) -> dict:
    overlaps = shared_words()
    question_vector = embed_question(client)
    doc_vectors, scores = score_docs(client, question_vector)
    length, by_cosine, by_dot, by_distance = three_measures(question_vector, doc_vectors)
    others, pair_scores = look_alikes(client)
    large_vector, cross = other_model(client, question_vector)
    again = client.embeddings.create(model=model("embedding").id, input=question).data[0].embedding
    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "openai": version("openai"),
            "model": model("embedding").id,
            "other_model": "text-embedding-3-large",
        },
        "question": question,
        "vector": {
            "dimensions": len(question_vector),
            "first": [round(x, 4) for x in question_vector[:4]],
            "length": length,
        },
        "docs": [
            {
                "name": doc.split(":")[0],
                "text": doc,
                "shared": shared,
                "cosine": score,
                "dot": float(np.dot(question_vector, vec)),
                "distance": float(np.linalg.norm(np.array(question_vector) - vec)),
            }
            for doc, (_, shared), score, vec in zip(docs, overlaps, scores, doc_vectors)
        ],
        "rankings": {"cosine": by_cosine, "dot": by_dot, "distance": by_distance},
        "look_alikes": [{"text": t, "cosine": s} for t, s in zip(others, pair_scores)],
        "other_model": {"dimensions": len(large_vector), "cosine": cross},
        "repeat": {"cosine": cosine(question_vector, again)},
    }


def main() -> None:
    result = run(OpenAI())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    load_env()
    main()
