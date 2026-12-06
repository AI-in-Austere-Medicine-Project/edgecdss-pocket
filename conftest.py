"""Shared by every test folder: the owner's-clips fixture, and the banner at the end of a run
when the hearing tests on the owner's voice were skipped (owner, 2026-12-05)."""
from tests.owner_clips import SKIPPED, banner, owner_clips  # noqa: F401  (the fixture)


def pytest_terminal_summary(terminalreporter):
    skipped = [r for r in terminalreporter.stats.get("skipped", []) if SKIPPED in str(r.longrepr)]
    text = banner(len(skipped))
    if text:
        terminalreporter.write_sep("!", "OWNER CLIPS SKIPPED", red=True, bold=True)
        terminalreporter.write_line(text, red=True, bold=True)
        terminalreporter.write_sep("!", red=True, bold=True)
