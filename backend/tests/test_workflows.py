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
        analysis={"confirmed_requirements": [], "clarification_questions": [{"id": "Q1", "question": "What is the deadline?"}]},
        brief={"overview": "Initial scope", "draft": "Initial scope", "deliverables": [],
               "completed": ["R1"], "questions": ["When should we launch?"]},
    ), user=user)
    return project, user


def make_proposal(project_id, proposed_brief):
    reply_id, proposal_id = str(uuid.uuid4()), str(uuid.uuid4())
    with workflows._database() as db:
        db.execute("INSERT INTO client_replies (id,project_id,reply_text,interpretation_json,created_at) VALUES (?,?,?,?,?)",
                   (reply_id, project_id, "Please update the overview.", "{}", workflows._now()))
        db.execute(
            "INSERT INTO change_proposals (id,project_id,reply_id,changes_json,proposed_brief_json,status,created_at,base_version)"
            " VALUES (?,?,?,?,?,'pending',?,?)",
            (proposal_id, project_id, reply_id, "[]", json.dumps(proposed_brief), workflows._now(),
             workflows._brief_version(db, project_id)),
        )
    return proposal_id


def test_project_and_version_persistence(isolated_db):
    project, user = make_project()
    assert workflows.get_project(project["id"], user=user)["brief"]["overview"] == "Initial scope"
    result = workflows.update_brief(project["id"], {"overview": "Edited"}, user=user)
    assert result["version"] == 2
    assert len(workflows.list_versions(project["id"], user=user)) == 2


def test_accept_reject_and_duplicate_decision(isolated_db):
    project, user = make_project()
    accepted = make_proposal(project["id"], {"draft": "Approved", "completed": []})
    result = workflows.decide_proposal(project["id"], accepted, workflows.ProposalDecision(decision="accept"), user=user)
    assert result["brief_updated"] is True
    assert result["brief"]["completed"] == ["R1"]
    assert workflows.get_project(project["id"], user=user)["brief"]["draft"] == "Approved"
    with pytest.raises(HTTPException) as error:
        workflows.decide_proposal(project["id"], accepted, workflows.ProposalDecision(decision="accept"), user=user)
    assert error.value.status_code == 409
    rejected = make_proposal(project["id"], {"draft": "Rejected"})
    result = workflows.decide_proposal(project["id"], rejected, workflows.ProposalDecision(decision="reject"), user=user)
    assert result["brief_updated"] is False
    assert workflows.get_project(project["id"], user=user)["brief"]["draft"] == "Approved"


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

def test_stale_proposal_and_stale_save_preserve_newer_workspace(isolated_db):
    project, user = make_project()
    proposal_id = make_proposal(project["id"], {"draft": "Old proposal"})
    newer = {**project["brief"], "draft": "Newer edits", "completed": ["R1", "R2"]}
    result = workflows.update_brief(project["id"], newer, expected_version=1, user=user)
    assert result["version"] == 2
    with pytest.raises(HTTPException) as stale:
        workflows.decide_proposal(project["id"], proposal_id, workflows.ProposalDecision(decision="accept"), user=user)
    assert stale.value.status_code == 409
    with pytest.raises(HTTPException) as stale_save:
        workflows.update_brief(project["id"], project["brief"], expected_version=1, user=user)
    assert stale_save.value.status_code == 409
    assert workflows.get_project(project["id"], user=user)["brief"] == newer


def test_reply_records_question_and_only_applies_draft_after_approval(isolated_db, monkeypatch):
    from backend import llm_client

    class TestClientProvider:
        is_mock = False

        def generate_json(self, system, prompt):
            assert "When should we launch?" in prompt
            return json.dumps({
                "changes": [{"current_value": "Initial scope", "proposed_value": "Launch in September"}],
                "proposed_draft": "Launch in September",
            })

    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setattr(llm_client, "get_client", lambda settings: TestClientProvider())
    project, user = make_project()
    created = workflows.interpret_client_reply(
        project["id"], workflows.ReplyCreate(reply_text="In September", question_id="Q1"), user=user,
    )
    assert workflows.get_project(project["id"], user=user)["brief"] == project["brief"]
    proposal = workflows.list_proposals(project["id"], user=user)[0]
    assert (proposal["reply_text"], proposal["question_id"], proposal["question_text"]) == (
        "In September", "Q1", "When should we launch?",
    )
    accepted = workflows.decide_proposal(
        project["id"], created["proposal_id"],
        workflows.ProposalDecision(decision="edit", edited_brief={"draft": "September, exact day open"}, question_status="partial"),
        user=user,
    )
    assert accepted["brief"]["draft"] == "September, exact day open"
    assert accepted["brief"]["question_statuses"] == {"Q1": "partial"}
    assert accepted["brief"]["questions"] == ["When should we launch?"]


def test_evidence_decisions_and_project_status_survive_reopening(isolated_db):
    project, user = make_project()
    review = {"The site needs login": {"classification": "directly_stated", "decision": "accepted"}}
    edited = {**project["brief"], "status": "Waiting for client", "evidence_reviews": review}
    workflows.update_brief(project["id"], edited, expected_version=project["version"], name="Renamed project", user=user)
    reopened = workflows.list_projects(user=user)[0]
    assert reopened["name"] == "Renamed project"
    assert reopened["brief"]["status"] == "Waiting for client"
    assert reopened["brief"]["evidence_reviews"] == review
    assert reopened["updated_at"] >= project["updated_at"]
