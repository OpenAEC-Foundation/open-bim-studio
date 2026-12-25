# SPDX-License-Identifier: MPL-2.0
"""Keep Dutch ribbon captions in sync with the built-in English controls."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]


def messages(language):
    path = ROOT / "localisation" / "messages" / (language + ".json")
    return json.loads(path.read_text(encoding="utf-8"))["messages"]


class RibbonLocalisation(unittest.TestCase):
    def test_dutch_covers_the_english_catalogue(self):
        english, dutch = messages("en"), messages("nl")
        self.assertEqual(set(english), set(dutch))
        for key in english:
            with self.subTest(key=key):
                self.assertTrue(english[key].strip() and dutch[key].strip())

    def test_builtin_captions_and_roles_have_keys(self):
        ui = (ROOT / "ui/panels/bim_ui.dl").read_text(encoding="utf-8")
        model = (ROOT / "bim/bim_model.dl").read_text(encoding="utf-8")
        tabs = ui.split("the bim ribbon tab names:", 1)[1].split("append bim extension tabs", 1)[0]
        labels = set(re.findall(r'bim ribbon (?:button|group titled) \(the string form of "([^"]+)"', ui))
        labels.update(re.findall(r'append \(the string form of "([^"]+)"\) to labels', tabs))
        for role in ("planar", "linear"):
            names = model.split(f"the bim name of {role} role {{", 1)[1].split("\n\n", 1)[0]
            labels.update(re.findall(r'return the string form of "([^"]+)"', names))
        # Existing app keys also serve the Lao translations.
        aliases = dict(re.findall(
            r'if english = \(the string form of "([^"]+)"\):\s+'
            r'return the bim message \(the string form of "([^"]+)"\)', ui))
        english = messages("en")
        missing = []
        for label in sorted(labels):
            key = aliases.get(label, "ribbon." + re.sub(r"[^A-Za-z0-9.-]", "_", label))
            if english.get(key) != label:
                missing.append(label)
        self.assertFalse(missing, f"Missing or colliding ribbon captions: {missing}")
