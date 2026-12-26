"""The add-on image: every architecture has a base image pinned by digest."""
import os
import re
import sys
import unittest

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ADDON = os.path.join(ROOT, "litra_ble_bridge")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from check_base_images import pinned_images  # noqa: E402


class BaseImageTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ADDON, "Dockerfile"), encoding="utf-8") as f:
            self.dockerfile = f.read()
        self.images = pinned_images(self.dockerfile)

    def test_every_from_line_is_pinned_or_the_stage_selector(self):
        from_lines = re.findall(r"^FROM .*$", self.dockerfile, re.M | re.I)
        self.assertEqual(from_lines[-1], "FROM base-${BUILD_ARCH}")
        self.assertEqual(len(from_lines) - 1, len(self.images))

    def test_one_stage_per_supported_architecture(self):
        with open(os.path.join(ADDON, "config.yaml"), encoding="utf-8") as f:
            arches = yaml.safe_load(f)["arch"]
        self.assertEqual(sorted(i["stage"] for i in self.images), sorted(arches))
        for image in self.images:
            self.assertEqual(image["arch"], image["stage"])

    def test_same_tag_on_every_architecture(self):
        self.assertEqual(len({i["tag"] for i in self.images}), 1)

    def test_no_build_yaml(self):
        # The Supervisor's schema refuses a digest there and silently falls back
        # to ghcr.io/home-assistant/base:latest, which overrides the Dockerfile.
        for name in ("build.yaml", "build.yml", "build.json"):
            self.assertFalse(os.path.exists(os.path.join(ADDON, name)), name)


if __name__ == "__main__":
    unittest.main()
