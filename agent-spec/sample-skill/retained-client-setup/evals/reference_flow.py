"""Reference implementation of the retained-client-setup skill, for evals.

Everything runs in memory. The outside services are fakes that count how often
they are called, so the evals can prove a step ran once, or not at all.
This mirrors ../SKILL.md and ../references/idempotency-guards.md.
"""
from dataclasses import dataclass, field
from itertools import count

REQUIRED = ("first_name", "last_name", "email")


@dataclass
class FakeService:
    """An outside service. Counts calls and remembers what it created."""
    name: str
    created: set = field(default_factory=set)
    calls: int = 0
    _ids: count = field(default_factory=lambda: count(1))

    def create(self):
        self.calls += 1
        new_id = f"{self.name}-{next(self._ids)}"
        self.created.add(new_id)
        return new_id

    def exists(self, item_id):
        return item_id in self.created


@dataclass
class World:
    pipeline: dict = field(default_factory=dict)   # pipeline_id -> record
    contacts: dict = field(default_factory=dict)   # email -> contact_id
    cases: dict = field(default_factory=dict)      # pipeline_id -> case record
    folders: FakeService = field(default_factory=lambda: FakeService("folder"))
    portal: FakeService = field(default_factory=lambda: FakeService("portal"))
    video: FakeService = field(default_factory=lambda: FakeService("video"))
    log: list = field(default_factory=list)
    _contact_ids: count = field(default_factory=lambda: count(1))

    def outside_calls(self):
        return self.folders.calls + self.portal.calls + self.video.calls


def setup_retained_client(world, pipeline_id):
    """Run the skill for one pipeline record. Safe to call any number of times."""
    rec = world.pipeline[pipeline_id]
    if rec.get("stage") != "Retained":
        return

    # 1. Validate before anything else
    missing = [f for f in REQUIRED if not str(rec.get(f) or "").strip()]
    if missing:
        rec["status"] = "Needs Attorney"
        rec["note"] = "Missing: " + ", ".join(missing)
        world.log.append(("needs_attorney", pipeline_id, tuple(missing)))
        return

    rec["status"] = "Processing"
    email = rec["email"].strip().lower()

    # 2. Find or create the contact, keyed on email
    if email not in world.contacts:
        world.contacts[email] = f"contact-{next(world._contact_ids)}"
    contact_id = world.contacts[email]

    # 3. Find or create the case, keyed on the pipeline record ID
    case = world.cases.setdefault(pipeline_id, {"contact": contact_id})

    # 4. Document folder, once
    if not case.get("folder_id"):
        case["folder_id"] = world.folders.create()

    # 5. Portal, once. A recorded ID that the service doesn't know is a mismatch:
    #    flag it and stop instead of clearing the field and retrying.
    if case.get("portal_id"):
        if not world.portal.exists(case["portal_id"]):
            rec["status"] = "Needs Attorney"
            rec["note"] = "Portal ID on file not found in portal service"
            world.log.append(("flag_mismatch", pipeline_id, case["portal_id"]))
            return
    else:
        case["portal_id"] = world.portal.create()

    # 6. Welcome video, once
    if not case.get("video_generation_id"):
        case["video_generation_id"] = world.video.create()

    rec["status"] = "Done"
    world.log.append(("done", pipeline_id))


def sweep(world):
    """The 15-minute safety net: set up any Retained record with no case."""
    for pipeline_id, rec in world.pipeline.items():
        if rec.get("stage") == "Retained" and pipeline_id not in world.cases:
            setup_retained_client(world, pipeline_id)
