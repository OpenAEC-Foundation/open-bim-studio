# SPDX-License-Identifier: MPL-2.0
import unittest
from tools.update_release_links import PACKAGES, links, render


def release(version, files, draft=False):
    return dict(tag_name=f"v{version}", id=version, draft=draft, prerelease=True,
                published_at=f"2026-12-0{version}T10:00:00Z",
                assets=[dict(name=f, size=1, state="uploaded") for f in files])


class ReleaseLinks(unittest.TestCase):
    def test_partial_release_and_draft(self):
        old = release(1, [*PACKAGES.values(), "SHA256SUMS.txt"])
        new = release(2, [next(iter(PACKAGES.values())), "SHA256SUMS.txt"])
        packages, checks = links([new, release(3, PACKAGES.values(), True), old])
        self.assertIn("/v2/Open-BIM-Studio-Windows", packages)
        self.assertIn("/v1/Open-BIM-Studio-Linux", packages)
        self.assertIn("/v1/Open-BIM-Studio-macOS", packages)
        self.assertEqual(checks.count("/v1/SHA256SUMS.txt"), 2)
        self.assertEqual(checks.count("/v2/SHA256SUMS.txt"), 1)
        self.assertNotIn("/v3/", packages)

    def test_missing_and_empty_files(self):
        old = release(1, PACKAGES.values())
        empty = release(2, PACKAGES.values())
        empty["assets"][0]["size"] = 0
        self.assertIn("/v1/Open-BIM-Studio-Windows", links([old, empty])[0])
        self.assertNotIn("SHA256", links([old])[1])
        with self.assertRaises(ValueError):
            links([empty])

    def test_idempotent_and_guarded(self):
        text = "Keep\n" + "<!-- downloads -->\nold\n<!-- /downloads -->\n" * 2
        with self.assertRaises(ValueError):
            render(text, "new", "hash")
        text += "<!-- checksums -->\nold\n<!-- /checksums -->\n"
        updated = render(text, "new", "hash")
        self.assertTrue(updated.startswith("Keep\n"))
        self.assertEqual(updated.count("new"), 2)
        self.assertEqual(render(updated, "new", "hash"), updated)
