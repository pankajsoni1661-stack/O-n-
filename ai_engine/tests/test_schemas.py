import json

import pytest
from pydantic import ValidationError

from backend.schemas import (
    AcceptanceCriterion,
    AnalysisResult,
    Contradiction,
    MissingItem,
    Requirement,
)


def test_requirement_parses_valid():
    r = Requirement(id="R1", description="User login", category="functional",
                    classification="confirmed", evidence="user login", confidence="high")
    assert r.evidence_valid is False and r.evidence_match == "none" and r.flags == []


def test_category_synonym_coerced():
    assert Requirement(id="R1", description="x", category="Non-Functional").category == "non_functional"
    assert Requirement(id="R1", description="x", category="feature").category == "functional"


def test_unknown_category_becomes_other():
    assert Requirement(id="R1", description="x", category="banana").category == "other"


def test_priority_coerced():
    assert MissingItem(id="M1", topic="t", priority="critical").priority == "HIGH"
    assert MissingItem(id="M1", topic="t", priority="med").priority == "MEDIUM"
    assert MissingItem(id="M1", topic="t", priority="banana").priority == "MEDIUM"


def test_bad_id_rejected():
    with pytest.raises(ValidationError):
        Requirement(id="X1", description="x")


def test_extra_fields_ignored():
    r = Requirement(id="R1", description="x", foo="bar")
    assert not hasattr(r, "foo")


def test_contradiction_needs_two_statements():
    with pytest.raises(ValidationError):
        Contradiction(id="C1", statements=[{"quote": "only one"}])


def test_approval_status_computed():
    assert AcceptanceCriterion(id="AC1", text="t", basis="confirmed").approval_status == "supported_by_request"
    ac = AcceptanceCriterion(id="AC2", text="t", basis="proposed")
    assert ac.approval_status == "needs_client_approval"
    assert ac.model_dump()["approval_status"] == "needs_client_approval"


def test_unknown_basis_defaults_to_proposed():
    assert AcceptanceCriterion(id="AC1", text="t", basis="whatever").basis == "proposed"


def test_result_json_serialisable():
    json.dumps(AnalysisResult().model_dump())