"""How work-order entries are added (owner, 2026-12-05): "Nearly every PR conflicts on the end
of the work-order log. Change how entries are added so PRs stop colliding there."

Each new entry is its own file, docs/log/<date>-<short-name>.md, so two PRs never edit the same
lines. The log in docs/WORK_ORDER.md keeps every entry made before 2026-12-05 where it is and
ends with a line saying where new entries go; nothing is added after that line.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORK_ORDER = ROOT / "docs" / "WORK_ORDER.md"
LOG = ROOT / "docs" / "log"
END = "New entries are not added here. Each is its own file in `docs/log/`"
NAME = re.compile(r"(\d{4}-\d\d-\d\d)-[a-z0-9]+(?:-[a-z0-9]+)*\.md")


def test_the_old_log_ends_with_where_new_entries_go_and_nothing_after_it():
    text = WORK_ORDER.read_text()
    assert END in text, "docs/WORK_ORDER.md must say where new log entries go"
    after = text.split(END, 1)[1].partition("\n")[2]          # everything after that line
    assert not after.strip(), f"entries were added to docs/WORK_ORDER.md after its last line: {after[:200]!r}"


def test_each_entry_is_its_own_dated_file():
    files = sorted(LOG.glob("*"))
    assert files, "docs/log/ has no entries"
    for f in files:
        m = NAME.fullmatch(f.name)
        assert m, f"{f.name}: name it YYYY-MM-DD-short-name.md (lower case, hyphens)"
        first = f.read_text().splitlines()[0]
        assert first.startswith(f"- {m.group(1)}"), f"{f.name}: the entry starts '- {m.group(1)} ...'"


def test_the_rules_stay_in_the_work_order():
    rules = WORK_ORDER.read_text().split("## Log")[0]
    assert "Only signed entries speak." in rules and "The owner merges." in rules
