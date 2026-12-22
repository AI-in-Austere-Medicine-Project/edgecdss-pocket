"""The README's worked example is the engine's own output, word for word.

And (from test_readme_header.py, merged here in layout batch 2, 2026-12-06): The README opens with the header every AI-AMP repo shares (owner, 2026-11-16, item 6):
name, one-line description, the notice, and links to the site, the portal and Substack."""
import pathlib
import re

from engine.session import boot

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_the_readme_example_is_what_the_engine_says():
    readme = (ROOT / "README.md").read_text()
    pairs = re.findall(r'Say "([^"]+)" It says "([^"]+)"', readme)
    assert len(pairs) >= 2
    s = boot()                              # the one drug list, the EMS set (2026-11-23)
    for phrase, said in pairs:
        assert s.handle(phrase).say == said, phrase


README = (ROOT / "README.md").read_text()

HEADER = """# EdgeCDSS Pocket

A wearable voice dose assistant. Signed doses only, no language model, no network.

> **Research prototype.** Not validated for clinical use. Not for patient care. Simulated scenarios only. Enter no patient information (PHI).

[Project site](https://ai-in-austere-medicine-project.github.io/pi-cloud-cdss/web/) · [Try it](https://cdss.arcanekg.com/pocket) · [Substack](https://aiamp.substack.com)
"""
# The Portal link goes to Pocket's own page, /pocket (owner's edit 01f57ed, 2026-12-07; kept, 2026-12-10).
# It reads "Try it" (owner, 2026-12-22).


def test_the_readme_opens_with_the_shared_header():
    assert README.startswith(HEADER)


def test_the_notice_is_stated_once():
    assert README.count("Research prototype") == 1


def test_the_readme_says_a_hold_names_no_alternative():
    """Owner ruling 1, 2026-12-07 (Pocket #78): "A hold never names another drug as an
    alternative. It says why it held and stops." The README must not describe an alternative."""
    assert "it never names another drug" in README
    assert "alternative" not in README.lower()
