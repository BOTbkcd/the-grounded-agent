from grounded.data import UNANSWERABLE, load_documents, load_questions


def test_every_question_points_at_a_document():
    doc_ids = {d["document_id"] for d in load_documents()}
    questions = load_questions()
    assert {q["document_id"] for q in questions} <= doc_ids


def test_five_questions_per_document():
    docs = load_documents()
    questions = load_questions()
    assert abs(len(questions) - 5 * len(docs)) <= 10


def test_unanswerable_questions_have_no_evidence():
    for q in load_questions():
        assert q["answerable"] == (q["answer"] != UNANSWERABLE)
        assert (q["evidence"] is None) == (not q["answerable"])


def test_about_a_fifth_is_unanswerable():
    qs = load_questions()
    share = sum(not q["answerable"] for q in qs) / len(qs)
    assert 0.15 < share < 0.25


def test_sample_pdf_belongs_to_a_document():
    from grounded.data import SAMPLE_PDF, SAMPLE_PDF_ID

    assert SAMPLE_PDF.read_bytes().startswith(b"%PDF")
    assert SAMPLE_PDF_ID in {d["document_id"] for d in load_documents()}
