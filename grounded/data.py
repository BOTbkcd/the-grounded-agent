"""The book's corpus: one RepliQA split, stored as two small files in data/repliqa/.

`fetch-data` rebuilds them from Hugging Face at a pinned revision. The text of each
document comes from the dataset's `document_extracted` column. One source PDF is kept
for the parsing topics.
"""

import gzip
import json
import shutil
from pathlib import Path

from grounded.config import DATA_DIR

REPO = "ServiceNow/repliqa"
REVISION = "bc880adc948fd3a70d5f8b2b3a1d1ee90d820dbd"  # pinned dataset commit
SPLIT = "repliqa_4"  # the most recently released split
UNANSWERABLE = "The answer is not found in the document."

REPLIQA_DIR = DATA_DIR / "repliqa"
DOCUMENTS = REPLIQA_DIR / "documents.jsonl.gz"
QUESTIONS = REPLIQA_DIR / "questions.jsonl.gz"
SAMPLE_PDF_ID = "kieamfzj"  # 4 pages, 68 KB: the only PDF the book uses
SAMPLE_PDF = REPLIQA_DIR / "sample" / f"{SAMPLE_PDF_ID}.pdf"


def _read(path: Path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def load_documents() -> list[dict]:
    """Each document: document_id, topic, path, text."""
    return _read(DOCUMENTS)


def load_questions() -> list[dict]:
    """Each question: question_id, document_id, question, answer, evidence, answerable.

    `evidence` is the passage that answers the question, or None. Annotators wrote it
    by hand: only about 74% of evidence passages appear in the document text even after
    whitespace is normalized (measured 2026-11-13), so match by overlap, not equality.
    """
    return _read(QUESTIONS)


def _write(path: Path, rows: list[dict]) -> None:
    # mtime=0 keeps the file byte-identical between runs, so git sees no change.
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
        for row in rows:
            gz.write((json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))


def build(parquet: Path) -> tuple[list[dict], list[dict]]:
    import pyarrow.parquet as pq

    rows = pq.read_table(parquet).to_pylist()
    docs: dict[str, dict] = {}
    questions = []
    for r in rows:
        docs.setdefault(
            r["document_id"],
            {
                "document_id": r["document_id"],
                "topic": r["document_topic"],
                "path": r["document_path"],
                "text": r["document_extracted"],
            },
        )
        answerable = r["answer"] != UNANSWERABLE
        questions.append(
            {
                "question_id": r["question_id"],
                "document_id": r["document_id"],
                "question": r["question"],
                "answer": r["answer"],
                "evidence": r["long_answer"] if answerable else None,
                "answerable": answerable,
            }
        )
    return (
        sorted(docs.values(), key=lambda d: d["document_id"]),
        sorted(questions, key=lambda q: q["question_id"]),
    )


def fetch_main() -> None:
    from huggingface_hub import hf_hub_download

    parquet = hf_hub_download(
        REPO, f"data/{SPLIT}-00000-of-00001.parquet", repo_type="dataset", revision=REVISION
    )
    docs, questions = build(Path(parquet))
    REPLIQA_DIR.mkdir(parents=True, exist_ok=True)
    _write(DOCUMENTS, docs)
    _write(QUESTIONS, questions)
    print(f"{len(docs)} documents, {len(questions)} questions -> {REPLIQA_DIR}")

    pdf = hf_hub_download(
        REPO, f"pdfs/{SPLIT}/{SAMPLE_PDF_ID}.pdf", repo_type="dataset", revision=REVISION
    )
    SAMPLE_PDF.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(pdf, SAMPLE_PDF)
    print(f"sample PDF -> {SAMPLE_PDF}")
