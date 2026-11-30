#!/usr/bin/env python3
"""Scenario evals for the retained-client-setup sample skill.

Each scenario sets up a situation the old automation got wrong, runs the
skill, and checks the rules held: exactly one of everything, stop and ask
when data is missing, and flag a mismatch instead of retrying.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from reference_flow import World, setup_retained_client, sweep  # noqa: E402


def client(**overrides):
    rec = {"stage": "Retained", "first_name": "Jordan", "last_name": "Reyes",
           "email": "jordan@example.com"}
    rec.update(overrides)
    return rec


def one_of_everything(w):
    assert len(w.cases) == 1, f"expected 1 case, got {len(w.cases)}"
    assert w.folders.calls == 1, f"expected 1 folder, got {w.folders.calls}"
    assert w.portal.calls == 1, f"expected 1 portal, got {w.portal.calls}"
    assert w.video.calls == 1, f"expected 1 video, got {w.video.calls}"


def new_client_gets_one_of_everything():
    w = World(pipeline={"P1": client()})
    setup_retained_client(w, "P1")
    one_of_everything(w)
    assert w.pipeline["P1"]["status"] == "Done"


def trigger_firing_twice_creates_no_duplicates():
    w = World(pipeline={"P1": client()})
    setup_retained_client(w, "P1")
    setup_retained_client(w, "P1")
    one_of_everything(w)


def sweep_after_instant_trigger_creates_no_duplicates():
    w = World(pipeline={"P1": client()})
    setup_retained_client(w, "P1")
    sweep(w)
    one_of_everything(w)


def sweep_catches_a_missed_trigger():
    w = World(pipeline={"P1": client()})
    sweep(w)
    one_of_everything(w)


def missing_email_stops_and_asks():
    w = World(pipeline={"P1": client(email="")})
    setup_retained_client(w, "P1")
    rec = w.pipeline["P1"]
    assert rec["status"] == "Needs Attorney"
    assert "email" in rec["note"]
    assert w.outside_calls() == 0, "called an outside service with a blank email"
    assert not w.cases, "created a case without required data"


def whitespace_only_name_counts_as_missing():
    w = World(pipeline={"P1": client(first_name="   ")})
    setup_retained_client(w, "P1")
    assert w.pipeline["P1"]["status"] == "Needs Attorney"
    assert w.outside_calls() == 0


def existing_contact_is_reused():
    w = World(pipeline={"P1": client()}, contacts={"jordan@example.com": "contact-existing"})
    setup_retained_client(w, "P1")
    assert len(w.contacts) == 1
    assert w.cases["P1"]["contact"] == "contact-existing"


def existing_portal_is_not_recreated():
    w = World(pipeline={"P1": client()})
    real_id = w.portal.create()
    w.portal.calls = 0
    w.cases["P1"] = {"contact": "contact-1", "portal_id": real_id}
    setup_retained_client(w, "P1")
    assert w.portal.calls == 0, "created a second portal"
    assert w.pipeline["P1"]["status"] == "Done"


def portal_mismatch_is_flagged_not_retried():
    w = World(pipeline={"P1": client()})
    w.cases["P1"] = {"contact": "contact-1", "portal_id": "portal-ghost"}
    setup_retained_client(w, "P1")
    rec = w.pipeline["P1"]
    assert rec["status"] == "Needs Attorney"
    assert w.portal.calls == 0, "cleared the field and retried instead of flagging"
    assert w.cases["P1"]["portal_id"] == "portal-ghost", "overwrote the recorded ID"


def non_retained_record_is_ignored():
    w = World(pipeline={"P1": client(stage="Consultation")})
    setup_retained_client(w, "P1")
    sweep(w)
    assert not w.cases and w.outside_calls() == 0


SCENARIOS = [
    new_client_gets_one_of_everything,
    trigger_firing_twice_creates_no_duplicates,
    sweep_after_instant_trigger_creates_no_duplicates,
    sweep_catches_a_missed_trigger,
    missing_email_stops_and_asks,
    whitespace_only_name_counts_as_missing,
    existing_contact_is_reused,
    existing_portal_is_not_recreated,
    portal_mismatch_is_flagged_not_retried,
    non_retained_record_is_ignored,
]

failures = 0
for scenario in SCENARIOS:
    name = scenario.__name__.replace("_", " ")
    try:
        scenario()
        print(f"ok   {name}")
    except AssertionError as e:
        failures += 1
        print(f"FAIL {name}: {e}")

print(f"\n{len(SCENARIOS) - failures}/{len(SCENARIOS)} scenarios passed.")
sys.exit(1 if failures else 0)
