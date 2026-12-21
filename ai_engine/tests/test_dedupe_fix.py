from backend.schemas import LLMExtraction
from backend.validator import build_verified_result

SRC = "The website must include a blog section for company news and a shop section for company news."


def make(ext: dict, source: str = SRC):
    return build_verified_result(LLMExtraction(**ext), source)


def req(id_, desc, evidence):
    return {"id": id_, "description": desc, "category": "functional",
            "classification": "confirmed", "evidence": evidence}


def test_similar_descriptions_with_different_evidence_are_not_merged():
    res = make({"requirements": [
        req("R1", "The website must include a blog section for company news", "a blog section for company news"),
        req("R2", "The website must include a shop section for company news", "a shop section for company news"),
    ]})
    assert [r.id for r in res.confirmed_requirements] == ["R1", "R2"]
    assert res.validation.duplicates_removed == 0


def test_same_evidence_still_merges():
    res = make({"requirements": [
        req("R1", "Blog section for company news", "a blog section for company news"),
        req("R2", "blog section for company news", "a blog section for company news"),
    ]})
    assert [r.id for r in res.confirmed_requirements] == ["R1"]
    assert res.validation.duplicates_removed == 1


def test_dropped_contradiction_warning_shows_quotes():
    res = make({"contradictions": [{
        "id": "C1", "certainty": "definite",
        "statements": [{"quote": "a blog section for company news"}, {"quote": "works fully offline"}],
    }]})
    assert res.contradictions == []
    assert any("works fully offline" in w for w in res.validation.warnings)