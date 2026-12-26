#!/usr/bin/env python3
"""Compare the pinned base images in the Dockerfile with the registry.

    python3 scripts/check_base_images.py

A digest pin never changes by itself, so an old base image would go unnoticed.
Fails when a tag points to a newer image than the pinned digest, and warns when
a pinned image is older than MAX_AGE_DAYS: its tag is probably no longer built
(end of life) and the tag itself needs a bump. Needs network access, therefore
it runs in the weekly CI run and not in tests/run-all.sh.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys
import urllib.request

DOCKERFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "..", "litra_ble_bridge", "Dockerfile")
FROM_RE = re.compile(
    r"^FROM ghcr\.io/(?P<repo>home-assistant/(?P<arch>[a-z0-9]+)-base-python)"
    r":(?P<tag>[\w.-]+)@(?P<digest>sha256:[0-9a-f]{64}) AS base-(?P<stage>\w+)$", re.M)
ACCEPT = ", ".join((
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
))
MAX_AGE_DAYS = 180


def pinned_images(dockerfile: str) -> list[dict[str, str]]:
    return [m.groupdict() for m in FROM_RE.finditer(dockerfile)]


def _get(path: str, token: str | None = None):
    headers = {"Accept": ACCEPT}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"https://ghcr.io/{path}", headers=headers)
    # nosemgrep: python.lang.security.audit.dynamic-urllib-use-detected.dynamic-urllib-use-detected -- fixed host, path from the reviewed Dockerfile
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.headers, json.load(resp)


def check(image: dict[str, str]) -> tuple[str, int]:
    """Return (digest the tag points to now, age of the pinned image in days)."""
    repo = image["repo"]
    token = _get(f"token?scope=repository:{repo}:pull")[1]["token"]
    current = _get(f"v2/{repo}/manifests/{image['tag']}", token)[0]["Docker-Content-Digest"]
    manifest = _get(f"v2/{repo}/manifests/{image['digest']}", token)[1]
    if "manifests" in manifest:  # an index: any real platform tells the age
        entry = next(m for m in manifest["manifests"]
                     if m["platform"]["architecture"] != "unknown")
        manifest = _get(f"v2/{repo}/manifests/{entry['digest']}", token)[1]
    config = _get(f"v2/{repo}/blobs/{manifest['config']['digest']}", token)[1]
    created = datetime.date.fromisoformat(config["created"][:10])
    today = datetime.datetime.now(datetime.timezone.utc).date()
    return current, (today - created).days


def main() -> int:
    with open(DOCKERFILE, encoding="utf-8") as f:
        images = pinned_images(f.read())
    if not images:
        print("::error::no pinned base images found in the Dockerfile")
        return 1
    failed = False
    for image in images:
        current, age = check(image)
        label = f"{image['arch']} {image['tag']}"
        if current != image["digest"]:
            failed = True
            print(f"::error::{label}: pinned {image['digest']}, the tag is now {current}")
        else:
            print(f"{label}: up to date, {age} days old")
        if age > MAX_AGE_DAYS:
            print(f"::warning::{label}: image is {age} days old, check whether the tag "
                  "is still maintained")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
