from __future__ import annotations

from app.session_store import SessionStore


def test_upsert_and_list_smes(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")

    profile = store.upsert_sme(
        name="Jane Doe",
        whatsapp_phone="whatsapp:+15551234567",
        linkedin_url="https://linkedin.example/jane",
        title="Director",
        team="Game Studio",
        role_mode="game_designer",
        vertical="Game Studio",
        expertise="Progressives and live table gameplay",
        notes="Strong on operator experience",
    )

    assert profile["name"] == "Jane Doe"
    assert profile["role_mode"] == "game_designer"

    profiles = store.list_smes()
    assert len(profiles) == 1
    assert profiles[0]["whatsapp_phone"] == "whatsapp:+15551234567"


def test_session_prefills_from_sme_profile(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    store.upsert_sme(
        name="Pat Cage",
        whatsapp_phone="whatsapp:+15550000001",
        title="Treasury Lead",
        team="Cage",
        role_mode="cage_operations",
        vertical="Cage Solutions",
        expertise="Chip movement and fills",
        notes="Knows treasury workflow",
    )

    session = store.get_session("whatsapp:+15550000001")

    assert session["participant_name"] == "Pat Cage"
    assert session["participant_role"] == "cage_operations"
    assert "Treasury Lead" in session["supporting_context"]
    assert "Chip movement and fills" in session["supporting_context"]


def test_recommend_smes_scores_topic_overlap(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    store.upsert_sme(
        name="Alex Progressive",
        whatsapp_phone="whatsapp:+15550000002",
        role_mode="game_designer",
        vertical="Game Studio",
        expertise="Progressives, jackpots, side bets",
    )
    store.upsert_sme(
        name="Casey Treasury",
        whatsapp_phone="whatsapp:+15550000003",
        role_mode="cage_operations",
        vertical="Cage Solutions",
        expertise="Treasury and cashier windows",
    )

    results = store.recommend_smes("next progressive jackpot flow for game studio", limit=2)

    assert results
    assert results[0]["name"] == "Alex Progressive"
    assert results[0]["match_score"] > 0


def test_reset_session_clears_messages_and_defaults(tmp_path):
    store = SessionStore(tmp_path / "sessions.db")
    store.get_session("whatsapp:+15550000004")
    store.update_session(
        "whatsapp:+15550000004",
        participant_name="Reset Me",
        participant_role="finance",
        initiative_name="Cash Audit",
        topic="Reconciliation",
        supporting_context="Some context",
    )
    store.add_message("whatsapp:+15550000004", "user", "Hello")

    store.reset_session("whatsapp:+15550000004")
    exported = store.export_session("whatsapp:+15550000004")

    assert exported["messages"] == []
    assert exported["session"]["participant_name"] == ""
    assert exported["session"]["participant_role"] == "product"
    assert exported["session"]["topic"] == ""
