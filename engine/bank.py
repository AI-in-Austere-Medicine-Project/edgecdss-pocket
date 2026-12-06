"""Load the exported bank, or refuse. EdgeCDSS already gated every entry at export;
this is the device's own check that what it holds is what was signed (rule 1, E1).

Pocket has no test mode. Anything marked as a bench test list (an entry with status
"test" or set "EMS-TEST", or a bank or manifest marked test) is refused, under any file
name. The switch that once loaded such a list (POCKET_TEST=1, 2026-11-13) was removed in
the code clean-up (PR B, 2026-12-05): no test list ships."""
import dataclasses
import hashlib
import json
import pathlib
import re

from engine.contracts import (SIGNOFF_AUTHORS, UNKNOWN, VALID_POPULATIONS, has_sentinel,
                              resolve_dose)
from engine.words import UNIT_WORDS

_REQUIRED = ("drug", "aliases", "indication", "indication_class", "population", "route",
             "rule", "cap", "repeat", "cautions", "serve_cautions", "contraindications",
             "dilution", "source", "page", "quote", "sources", "signoff", "signer", "date")


TEST_SET = "EMS-TEST"
ROOT = pathlib.Path(__file__).resolve().parents[1]
# One drug list on the device, the EMS set (owner, 2026-11-23: "Pocket carries one drug
# list, the EMS set only").
BANK_DIR = ROOT / "bank" / "ems"
# Retired banks stay in the repo, signed and unchanged, and are never loaded by Pocket
# (owner, 2026-11-23: "Retire the PFC bank: keep the file in the repo, unloaded and marked
# retired with the date. Do not delete signed work."). Each holds a RETIRED.json marker.
# Only a caller that says retired=True reads one: the tests that use its signed entries
# as fixtures for the engine's own behaviour.
RETIRED_DIR = ROOT / "bank" / "retired"
PFC_RETIRED = RETIRED_DIR / "pfc"
RETIRED_FILE = "RETIRED.json"
SIGNED_NAMES = {"bank": "bank.json", "kit": "kit.json", "manifest": "manifest.json"}
NOT_TESTING = "this is a test set; Pocket does not load test sets"
# How an EMS entry was signed (owner, 2026-11-22): the record never claims an item was
# individually read when it was not.
READ = "individually read by owner"
BULK = "bulk-signed by owner without item review"
REVIEWS = (READ, BULK)
VIAL_ROUTES = ("IV", "IM", "IN", "PO", "NEB")


class BankRefused(Exception):
    """The reason is short enough to be spoken at boot."""


@dataclasses.dataclass(frozen=True)
class Bank:
    entries: list
    kit: dict
    no_signed_dose: list
    version: str
    hash: str
    commit: str
    kit_id: str = ""
    set: str = ""                 # the set its manifest names ("EMS"); the retired PFC files name none
    silent: list = dataclasses.field(default_factory=list)

    @property
    def signed_drugs(self) -> set:
        return {e["drug"] for e in self.entries}

    @property
    def silent_drugs(self) -> set:
        """Signed, but Pocket cannot say any of their doses yet (mEq, topical, ...)."""
        return {s["drug"] for s in self.silent} - self.signed_drugs


def entry_problem(e: dict):
    missing = [f for f in _REQUIRED if f not in e]
    if missing:
        return f"missing {', '.join(missing)}"
    if e.get("status") == "test" or e.get("set") == TEST_SET:
        return NOT_TESTING
    if e["signoff"] is not True:
        return "unsigned"
    if str(e["signer"]).strip() not in SIGNOFF_AUTHORS:
        return f"signer {e['signer']} is not authorised"
    if not str(e["date"]).strip():
        return "no signature date"
    if e.get("set") == "EMS" and e.get("review") not in REVIEWS:
        return "it does not say how it was signed"
    return _shape_problem(e)


def _silent_problem(s: dict):
    """A signed entry Pocket does not say: signed like any other, and never a dose."""
    if s.get("signoff") is not True or str(s.get("signer") or "").strip() not in SIGNOFF_AUTHORS:
        return "unsigned"
    if not str(s.get("date") or "").strip():
        return "no signature date"
    if s.get("review") not in REVIEWS:
        return "it does not say how it was signed"
    if "rule" in s or not s.get("silent_because"):
        return "a silent entry with a dose"
    return None


def _shape_problem(e: dict):
    if has_sentinel(e):
        return "an unfinished field"
    floor = e.get("min_weight")
    if floor is not None and not (
            isinstance(floor, dict) and isinstance(floor.get("kg"), (int, float)) and floor["kg"] > 0
            and isinstance(floor.get("exclusive"), bool) and str(floor.get("from") or "").strip()):
        return "a weight floor that is not a weight"
    if e["population"] not in VALID_POPULATIONS:
        return f"population {e['population']}"
    if not e["sources"] or not str(e["source"]).strip():
        return "no source"
    if resolve_dose(e, 70.0)["kind"] == UNKNOWN:
        return "an unusable dose"
    if (e["rule"] or {}).get("units") not in UNIT_WORDS:
        return "a unit it cannot say"
    return None


def _vial_problem(v: dict):
    if str(v.get("signer") or "").strip() not in SIGNOFF_AUTHORS:
        return "unsigned"
    if not str(v.get("date") or "").strip() or has_sentinel(v):
        return "unsigned"
    conc = v.get("concentration_mg_ml")
    if not isinstance(conc, (int, float)) or conc <= 0:
        return "no strength"
    routes = v.get("routes")
    if routes is not None and not (isinstance(routes, list) and routes
                                   and all(r in VIAL_ROUTES for r in routes)):
        return "routes that are not routes"
    return None


def _read(path: pathlib.Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError:
        raise BankRefused(f"{path.name} is missing") from None


def _json(blob: bytes, name: str):
    try:
        return json.loads(blob)
    except ValueError:
        raise BankRefused(f"{name} is unreadable") from None


def retired(directory) -> dict:
    """The retirement marker of a bank directory, or {}."""
    path = pathlib.Path(directory) / RETIRED_FILE
    return _json(_read(path), "retired marker") if path.exists() else {}


def load_bank(directory, retired_ok=False) -> Bank:
    """A retired bank is refused unless retired_ok (tests only)."""
    d = pathlib.Path(directory)
    mark = retired(d)
    if mark and not retired_ok:
        raise BankRefused(f"this bank was retired on {mark.get('date')}")
    names = SIGNED_NAMES
    manifest = _json(_read(d / names["manifest"]), "manifest")
    bank_blob, kit_blob = _read(d / names["bank"]), _read(d / names["kit"])
    sums = manifest.get("sha256") or {}
    for name, blob in ((names["bank"], bank_blob), (names["kit"], kit_blob)):
        if sums.get(name) != hashlib.sha256(blob).hexdigest():
            raise BankRefused(f"{name} does not match its hash")
    bank, kit = _json(bank_blob, "bank"), _json(kit_blob, "kit")
    marked_test = (manifest.get("test") is True or bank.get("test") is True
                   or TEST_SET in (manifest.get("set"), bank.get("set")))
    if marked_test:
        raise BankRefused(NOT_TESTING)

    version = str(manifest.get("bank_version") or "")
    if not version or bank.get("bank_version") != version:
        raise BankRefused("no bank version")
    for label in (version, str(manifest.get("kit_id")), str(kit.get("kit_id"))):
        if "example" in label.lower():
            raise BankRefused("this is an EXAMPLE bank")
    commit = str(manifest.get("edgecdss_commit") or "")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise BankRefused("no EdgeCDSS commit")

    entries = bank.get("entries") or []
    if not entries:
        raise BankRefused("no signed entries")
    for e in entries:
        why = entry_problem(e)
        if why:
            raise BankRefused(f"{e.get('drug')} {e.get('route')}: {why}")
    for name in bank.get("no_signed_dose") or []:
        if set(name) - {"drug", "aliases"}:
            raise BankRefused(f"unsigned {name.get('drug')} carries more than its name")

    silent = bank.get("signed_silent") or []
    for sl in silent:
        why = _silent_problem(sl)
        if why:
            raise BankRefused(f"{sl.get('drug')} {sl.get('route')}: {why}")

    vials = {}
    for v in kit.get("vials") or []:
        why = _vial_problem(v)
        if why:
            raise BankRefused(f"{v.get('drug')} vial: {why}")
        vials.setdefault(v["drug"], []).append(v)

    return Bank(entries=entries, kit=vials, no_signed_dose=bank.get("no_signed_dose") or [],
                version=version, hash=sums[names["bank"]], commit=commit,
                kit_id=str(manifest.get("kit_id") or ""), silent=silent,
                set=str(manifest.get("set") or ""))
