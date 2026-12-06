from backend.core.passages import best_passage, relevant_sentences, relevant_text

_TEXT = (
    "Home About Contact Login. "
    "Artificial intelligence is the capability of computational systems to perform tasks associated with human intelligence. "
    "Our cookie policy explains how we use cookies on this website for many reasons. "
    "Machine learning is a subset of artificial intelligence that learns patterns from data. "
    "Buy tickets now for the summer festival happening in the city this year."
)


def test_relevant_sentences_prefer_query_terms_and_keep_order():
    picked = relevant_sentences(_TEXT, "artificial intelligence", limit=2)
    assert len(picked) == 2
    assert picked[0].startswith("Artificial intelligence is")
    assert picked[1].startswith("Machine learning")


def test_best_passage_skips_navigation_and_unrelated_text():
    passage = best_passage(_TEXT, "artificial intelligence")
    assert "cookie" not in passage
    assert "Home About" not in passage
    assert "Artificial intelligence" in passage


def test_best_passage_is_empty_when_nothing_matches():
    assert best_passage(_TEXT, "quantum chromodynamics") == ""


def test_relevant_text_falls_back_to_prefix_when_nothing_matches():
    assert relevant_text(_TEXT, "quantum chromodynamics", max_chars=40) == _TEXT[:40]
