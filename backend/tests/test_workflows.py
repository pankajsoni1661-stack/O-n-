import json
import uuid

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import workflows


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIEFREADY_DB_PATH", str(tmp_path / "briefready-test.db"))
    workflows.init_db()


def make_project():
    user_id = str(uuid.uuid4())
    user = {"id": user_id, "email": "tester@example.com"}
    with workflows._database() as db:
        db.execute("INSERT INTO users VALUES (?,?,?,?)", (user_id, user["email"], "test-hash", workflows._now()))
    project = workflows.create_project(workflows.ProjectCreate(
        name="Test project",
        original_request="Build a small project dashboard for the team.",
        analysis={"confirmed_requirements": []},
        brief={"overview": "Initial scope", "deliverables": []},
    ), user=user)
    return project, user


def make_proposal(project_id, proposed_brief):
    reply_id, proposal_id = str(uuid.uuid4()), str(uuid.uuid4())
    with workflows._database() as db:
        db.execute("INSERT INTO client_replies VALUES (?,?,?,?,?)",
                   (reply_id, project_id, "Please update the overview.", "{}", workflows._now()))
        db.execute("INSERT INTO change_proposals VALUES (?,?,?,?,?,'pending',NULL,?,NULL)",
                   (proposal_id, project_id, reply_id, "[]", json.dumps(proposed_brief), workflows._now()))
    return proposal_id


def test_project_and_version_persistence(isolated_db):
    project, user = make_project()
    assert workflows.get_project(project["id"], user=user)["brief"]["overview"] == "Initial scope"
    result = workflows.update_brief(project["id"], {"overview": "Edited"}, user=user)
    assert result["version"] == 2
    assert len(workflows.list_versions(project["id"], user=user)) == 2


def test_accept_reject_and_duplicate_decision(isolated_db):
    project, user = make_project()
    accepted = make_proposal(project["id"], {"overview": "Approved"})
    result = workflows.decide_proposal(project["id"], accepted, workflows.ProposalDecision(decision="accept"), user=user)
    assert result["brief_updated"] is True
    assert workflows.get_project(project["id"], user=user)["brief"]["overview"] == "Approved"
    with pytest.raises(HTTPException) as error:
        workflows.decide_proposal(project["id"], accepted, workflows.ProposalDecision(decision="accept"), user=user)
    assert error.value.status_code == 409
    rejected = make_proposal(project["id"], {"overview": "Rejected"})
    result = workflows.decide_proposal(project["id"], rejected, workflows.ProposalDecision(decision="reject"), user=user)
    assert result["brief_updated"] is False
    assert workflows.get_project(project["id"], user=user)["brief"]["overview"] == "Approved"


def test_client_reply_creates_pending_proposal(isolated_db, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    project, user = make_project()
    result = workflows.interpret_client_reply(project["id"], workflows.ReplyCreate(
        reply_text="Please clarify the delivery date."
    ), user=user)
    assert result["status"] == "pending_review"
    assert workflows.get_project(project["id"], user=user)["brief"]["overview"] == "Initial scope"
    assert workflows.list_proposals(project["id"], user=user)[0]["status"] == "pending"


def test_mock_evidence_requires_human_review(isolated_db, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    _, user = make_project()
    result = workflows.assess_claim_evidence(workflows.EvidenceAssessmentRequest(
        original_request="Build a small project dashboard for the team.",
        claims=["The system uses biometric authentication."],
    ), user=user)
    assert result["human_review_required"] is True
    assert result["assessments"][0]["classification"] == "needs_clarification"
    assert result["assessments"][0]["evidence_valid"] is False


def test_authentication_and_tenant_isolation(isolated_db):
    from app.main import app
    client = TestClient(app)
    a = client.post("/api/v1/auth/register", json={"email": "owner@example.com", "password": "correct horse battery staple"})
    b = client.post("/api/v1/auth/register", json={"email": "other@example.com", "password": "another correct horse battery"})
    assert a.status_code == 201 and b.status_code == 201
    token_a, token_b = a.json()["access_token"], b.json()["access_token"]
    created = client.post("/api/v1/projects", headers={"Authorization": "Bearer " + token_a}, json={
        "name": "Private project", "original_request": "Build a private project workspace for my team.",
        "analysis": {}, "brief": {"overview": "Private"},
    })
    assert created.status_code == 201
    project_id = created.json()["id"]
    assert client.get("/api/v1/projects", headers={"Authorization": "Bearer " + token_b}).json() == []
    assert client.get("/api/v1/projects/" + project_id, headers={"Authorization": "Bearer " + token_b}).status_code == 404
    assert client.get("/api/v1/projects").status_code == 401


def test_duplicate_registration_rejected(isolated_db):
    from app.main import app
    client = TestClient(app)
    payload = {"email": "unique@example.com", "password": "long enough password"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert client.post("/api/v1/auth/register", json=payload).status_code == 409


def test_routes_are_registered(isolated_db):
    from app.main import app
    paths = set(app.openapi()["paths"])
    assert "/api/v1/auth/register" in paths
    assert "/api/v1/projects/{project_id}/replies" in paths
    assert "/api/v1/projects/{project_id}/proposals" in paths
    assert "/api/v1/evidence/assess" in paths
