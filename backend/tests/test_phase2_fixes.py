"""
Unit tests for Phase 2 fixes (items 5-10, plus invalid JSON handling).
Uses an in-memory SQLite DB and mocks get_llm so no Postgres or Groq calls are needed.
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure `backend/` is on sys.path so `app.*` imports resolve
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import Base  # noqa: E402
from app.models.hcp import HCP  # noqa: E402
from app.models.interaction import Interaction  # noqa: E402
from app.schemas.interaction import InteractionOut  # noqa: E402
from app.services.interaction_service import (  # noqa: E402
    create_interaction,
    get_or_create_hcp,
    normalize_hcp_name,
    search_interactions,
    to_out_dict,
    update_interaction,
)
from app.langgraph.tools import (  # noqa: E402
    edit_interaction,
    generate_summary,
    log_interaction,
    search_interaction,
    suggest_followup,
)


def _fake_llm(content: str):
    return SimpleNamespace(invoke=lambda _prompt: SimpleNamespace(content=content))


@pytest.fixture()
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


# ---------------------------------------------------------------------------
# Item 5: Chat must NOT save directly; Save updates HCP fields & allows clear
# ---------------------------------------------------------------------------
def test_log_interaction_does_not_save_to_db(db):
    extracted = {
        "hcp_name": "Dr. Sharma",
        "specialty": "Cardiology",
        "hospital": "City General",
        "date": "2026-12-22",
        "interaction_type": "In-person",
        "topics": ["Trial data"],
        "products": ["CardioPlus"],
        "materials": ["Brochure"],
        "sentiment": "Positive",
        "followup_required": True,
        "followup_date": "2026-12-29",
        "notes": "Interested in samples",
    }
    state = {"user_input": "Met Dr. Sharma today about CardioPlus"}
    with patch.object(log_interaction, "get_llm", return_value=_fake_llm(json.dumps(extracted))):
        out_state = log_interaction.run(state, db)

    assert db.query(Interaction).count() == 0
    assert out_state["result"]["status"] == "draft"
    assert "id" not in out_state["interaction_data"]
    assert out_state["interaction_data"]["hcp_name"] == "Dr. Sharma"


def test_update_interaction_updates_hcp_and_clears_fields(db):
    created = create_interaction(
        db,
        {
            "hcp_name": "Dr. Sharma",
            "specialty": "Cardiology",
            "hospital": "City General",
            "date": "2026-12-22",
            "products": ["CardioPlus"],
            "topics": ["Dosing"],
            "materials": ["Brochure"],
            "notes": "Initial note",
            "followup_required": True,
            "followup_date": "2026-12-29",
        },
    )

    updated = update_interaction(
        db,
        created.id,
        {
            "hcp_name": "Dr. Mehta",
            "specialty": "Neurology",
            "hospital": None,
            "notes": None,
            "topics": [],
            "followup_date": "",
        },
    )
    out = InteractionOut(**to_out_dict(updated))

    assert out.id == created.id
    assert out.hcp_name == "Dr. Mehta"
    assert out.specialty == "Neurology"
    assert out.hospital is None
    assert out.notes is None
    assert out.topics == []
    assert out.followup_date is None


def test_new_draft_strips_previous_record_id(db):
    state = {
        "user_input": "Met Dr. Rao today about NeuroMax",
        "draft_data": {"id": 99, "hcp_id": 42, "hcp_name": "Dr. Rao"},
    }
    extracted = {
        "hcp_name": "Dr. Rao",
        "date": "2026-12-22",
        "products": ["NeuroMax"],
        "topics": [],
        "materials": [],
        "followup_required": False,
    }
    with patch.object(log_interaction, "get_llm", return_value=_fake_llm(json.dumps(extracted))):
        out_state = log_interaction.run(state, db)

    assert out_state["result"]["status"] == "draft"
    assert "id" not in out_state["interaction_data"]
    assert "hcp_id" not in out_state["interaction_data"]


# ---------------------------------------------------------------------------
# Item 6: Keep incomplete draft so the next message fills missing fields
# ---------------------------------------------------------------------------
def test_incomplete_draft_preserved_and_filled_next_turn(db):
    turn1 = {
        "hcp_name": "Dr. Verma",
        "specialty": "Cardiology",
        "hospital": "Apollo",
        "date": "2026-12-22",
        "products": [],
        "topics": ["Efficacy"],
        "materials": [],
        "sentiment": "Neutral",
        "followup_required": False,
        "followup_date": None,
        "notes": None,
    }
    with patch.object(log_interaction, "get_llm", return_value=_fake_llm(json.dumps(turn1))):
        s1 = log_interaction.run({"user_input": "Met Dr. Verma today about efficacy"}, db)

    assert s1["result"]["status"] == "incomplete"
    assert "Products Discussed" in s1["result"]["missing_fields"]

    # Turn 2 only supplies the missing product
    turn2 = {
        "hcp_name": None,
        "specialty": None,
        "hospital": None,
        "date": None,
        "products": ["CardioPlus"],
        "topics": [],
        "materials": [],
        "sentiment": None,
        "followup_required": False,
        "followup_date": None,
        "notes": None,
    }
    with patch.object(log_interaction, "get_llm", return_value=_fake_llm(json.dumps(turn2))):
        s2 = log_interaction.run(
            {"user_input": "CardioPlus", "draft_data": s1["interaction_data"]}, db
        )

    assert s2["result"]["status"] == "draft"
    assert s2["interaction_data"]["hcp_name"] == "Dr. Verma"
    assert s2["interaction_data"]["specialty"] == "Cardiology"
    assert s2["interaction_data"]["date"] == "2026-12-22"
    assert s2["interaction_data"]["products"] == ["CardioPlus"]
    assert db.query(Interaction).count() == 0


# ---------------------------------------------------------------------------
# Item 7: Filter by product BEFORE applying the 20-result limit
# ---------------------------------------------------------------------------
def test_search_filters_by_product_before_limit(db):
    # Create 2 oldest rows with RareDrug, then 23 newer rows with CommonDrug
    for i in range(2):
        create_interaction(
            db,
            {"hcp_name": f"Dr. Old {i}", "date": "2026-11-01", "products": ["RareDrug"]},
        )
    for i in range(23):
        create_interaction(
            db,
            {"hcp_name": f"Dr. New {i}", "date": "2026-12-01", "products": ["CommonDrug"]},
        )

    results = search_interactions(db, product="raredrug", limit=20)
    assert len(results) == 2
    assert {r.hcp.name for r in results} == {"Dr. Old 0", "Dr. Old 1"}


# ---------------------------------------------------------------------------
# Item 8: Show search results in chat reply, not only the count
# ---------------------------------------------------------------------------
def test_search_reply_includes_result_details(db):
    created = create_interaction(
        db,
        {
            "hcp_name": "Dr. Sharma",
            "date": "2026-12-20",
            "products": ["CardioPlus"],
            "sentiment": "Positive",
        },
    )
    filters_json = json.dumps({"hcp_name": "Dr Sharma", "product": None})
    with patch.object(search_interaction, "get_llm", return_value=_fake_llm(filters_json)):
        out_state = search_interaction.run({"user_input": "show meetings with Dr Sharma"}, db)

    reply = out_state["reply"]
    assert f"#{created.id}" in reply
    assert "Dr. Sharma" in reply
    assert "2026-12-20" in reply
    assert "CardioPlus" in reply
    assert "Positive" in reply


# ---------------------------------------------------------------------------
# Item 9: Treat "Dr. Sharma", "Dr Sharma", and "dr sharma" as the same doctor
# ---------------------------------------------------------------------------
def test_hcp_name_normalization_reuses_same_doctor(db):
    assert normalize_hcp_name("Dr. Sharma") == normalize_hcp_name("Dr Sharma")
    assert normalize_hcp_name("Dr Sharma") == normalize_hcp_name("dr sharma")

    h1 = get_or_create_hcp(db, "Dr. Sharma", specialty="Cardiology")
    h2 = get_or_create_hcp(db, "Dr Sharma")
    h3 = get_or_create_hcp(db, "dr sharma", hospital="City General")

    assert h1.id == h2.id == h3.id
    assert db.query(HCP).count() == 1
    assert h3.specialty == "Cardiology"
    assert h3.hospital == "City General"

    create_interaction(db, {"hcp_name": "Dr. Sharma", "date": "2026-12-22", "products": ["CardioPlus"]})
    assert len(search_interactions(db, hcp_name="dr sharma")) == 1


# ---------------------------------------------------------------------------
# Item 10: Edit, summary, and follow-up must NOT fall back to latest record
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("tool_module", [edit_interaction, generate_summary, suggest_followup])
def test_tools_ask_which_record_when_none_selected(db, tool_module):
    created = create_interaction(
        db,
        {
            "hcp_name": "Dr. Sharma",
            "date": "2026-12-22",
            "products": ["CardioPlus"],
            "sentiment": "Neutral",
        },
    )
    out_state = tool_module.run(
        {"user_input": "do it", "active_interaction_id": None}, db
    )

    assert out_state["result"]["error"] == "no_active_interaction"
    assert "which interaction" in out_state["reply"].lower()
    # Record must remain untouched
    refreshed = db.query(Interaction).filter(Interaction.id == created.id).first()
    assert refreshed.sentiment == "Neutral"
    assert refreshed.summary is None


# ---------------------------------------------------------------------------
# Bonus (Item 11): Invalid JSON returns a clear error
# ---------------------------------------------------------------------------
def test_log_interaction_handles_invalid_json(db):
    with patch.object(log_interaction, "get_llm", return_value=_fake_llm("not valid json {{{")):
        out_state = log_interaction.run({"user_input": "Met Dr. Sharma"}, db)

    assert out_state["result"]["error"] == "invalid_json"
    assert "invalid response" in out_state["reply"].lower()


# ---------------------------------------------------------------------------
# Phase 4 (Item 15): Each rep sees and updates only their own records
# ---------------------------------------------------------------------------
def test_interactions_isolated_per_owner(db):
    from app.services.interaction_service import get_interaction

    rec_a = create_interaction(
        db,
        {"hcp_name": "Dr. Sharma", "date": "2026-12-22", "products": ["CardioPlus"]},
        owner_id=1,
    )
    rec_b = create_interaction(
        db,
        {"hcp_name": "Dr. Sharma", "date": "2026-12-22", "products": ["NeuroMax"]},
        owner_id=2,
    )

    assert [r.id for r in search_interactions(db, owner_id=1)] == [rec_a.id]
    assert [r.id for r in search_interactions(db, owner_id=2)] == [rec_b.id]
    assert get_interaction(db, rec_b.id, owner_id=1) is None
    assert update_interaction(db, rec_b.id, {"notes": "hack"}, owner_id=1) is None


# ---------------------------------------------------------------------------
# Follow-up Fix (Item 1): HCP records scoped to owner + safe for legacy rows
# ---------------------------------------------------------------------------
def test_hcp_records_isolated_per_owner_and_legacy_safe(db):
    rec_a = create_interaction(
        db,
        {
            "hcp_name": "Dr. Sharma",
            "specialty": "Cardiology",
            "hospital": "City General",
            "date": "2026-12-22",
            "products": ["CardioPlus"],
        },
        owner_id=1,
    )
    rec_b = create_interaction(
        db,
        {
            "hcp_name": "Dr Sharma",
            "specialty": "Neurology",
            "hospital": "Apollo",
            "date": "2026-12-22",
            "products": ["NeuroMax"],
        },
        owner_id=2,
    )

    assert rec_a.hcp_id != rec_b.hcp_id
    assert db.query(HCP).count() == 2

    # Rep B edits their HCP; Rep A's HCP must stay untouched
    update_interaction(
        db,
        rec_b.id,
        {"specialty": "Orthopedics", "hospital": None},
        owner_id=2,
    )
    db.refresh(rec_a)
    db.refresh(rec_b)
    assert rec_a.hcp.specialty == "Cardiology"
    assert rec_a.hcp.hospital == "City General"
    assert rec_b.hcp.specialty == "Orthopedics"
    assert rec_b.hcp.hospital is None

    # Legacy HCP (owner_id=None) linked to an owner's interaction must not be mutated in place
    legacy_hcp = HCP(owner_id=None, name="Dr. Legacy", specialty="General", hospital="Old Clinic")
    db.add(legacy_hcp)
    db.commit()
    db.refresh(legacy_hcp)
    legacy_int = Interaction(owner_id=1, hcp_id=legacy_hcp.id, date="2026-12-01", products=["DrugX"])
    db.add(legacy_int)
    db.commit()
    db.refresh(legacy_int)

    update_interaction(db, legacy_int.id, {"specialty": "Cardiology"}, owner_id=1)
    db.refresh(legacy_hcp)
    db.refresh(legacy_int)
    assert legacy_hcp.specialty == "General"
    assert legacy_int.hcp.owner_id == 1
    assert legacy_int.hcp.specialty == "Cardiology"
    assert legacy_int.hcp_id != legacy_hcp.id


# ---------------------------------------------------------------------------
# Draft followup_required preservation & explicit false override
# ---------------------------------------------------------------------------
def test_draft_update_keeps_followup_required_when_not_mentioned(db):
    existing_draft = {
        "hcp_name": "Dr. Sharma",
        "date": "2026-12-22",
        "products": [],
        "topics": [],
        "materials": [],
        "followup_required": True,
        "followup_date": "2026-12-29",
    }
    captured = {}

    def fake_invoke(prompt):
        captured["prompt"] = prompt
        return SimpleNamespace(
            content=json.dumps({
                "hcp_name": None,
                "specialty": None,
                "hospital": None,
                "date": None,
                "interaction_type": None,
                "topics": [],
                "products": ["CardioPlus"],
                "materials": [],
                "sentiment": None,
                "followup_required": None,
                "followup_date": None,
                "notes": None,
            })
        )

    fake_llm = SimpleNamespace(invoke=fake_invoke)
    with patch.object(log_interaction, "get_llm", return_value=fake_llm):
        out_state = log_interaction.run(
            {"user_input": "CardioPlus", "draft_data": existing_draft}, db
        )

    assert '"followup_required": null' in captured["prompt"]
    assert out_state["result"]["status"] == "draft"
    assert out_state["interaction_data"]["followup_required"] is True
    assert out_state["interaction_data"]["followup_date"] == "2026-12-29"
    assert out_state["interaction_data"]["products"] == ["CardioPlus"]


def test_draft_update_sets_followup_required_false_when_explicit(db):
    existing_draft = {
        "hcp_name": "Dr. Sharma",
        "date": "2026-12-22",
        "products": ["CardioPlus"],
        "topics": [],
        "materials": [],
        "followup_required": True,
        "followup_date": "2026-12-29",
    }
    turn2 = {
        "hcp_name": None,
        "specialty": None,
        "hospital": None,
        "date": None,
        "interaction_type": None,
        "topics": [],
        "products": [],
        "materials": [],
        "sentiment": None,
        "followup_required": False,
        "followup_date": None,
        "notes": None,
    }
    with patch.object(log_interaction, "get_llm", return_value=_fake_llm(json.dumps(turn2))):
        out_state = log_interaction.run(
            {"user_input": "no follow-up needed", "draft_data": existing_draft}, db
        )

    assert out_state["result"]["status"] == "draft"
    assert out_state["interaction_data"]["followup_required"] is False
