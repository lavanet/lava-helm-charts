"""Build the Lava images for the tags in .github/tags.yaml and push them.

Environment:
  TAGS          JSON list of Lava release tags.
  REGISTRY      Registry path the images are pushed to.
  USE_CACHE     Use the local buildx cache when set to a true value.
  WAIT_MINUTES  How long after a release is published to wait for its binaries (default 60).
  GITHUB_TOKEN  Optional; raises the GitHub API rate limit.
"""

import json
import os
import subprocess
import sys
import time
from datetime import datetime
from typing import Dict, List, Set, Tuple

import requests

RELEASES_URL = "https://api.github.com/repos/lavanet/lava/releases?per_page=100"

# the release binaries the Dockerfiles download
BINARIES = ["lavad", "lavap", "lavavisor"]

IMAGES = [
    ["rpc", "lava-rpc"],
    ["provider", "lava-provider"],
    ["consumer", "lava-consumer"],
    ["lavad", "lavad"],
    ["lavap", "lavap"],
    ["lavavisor", "lavavisor"],
]


def get_tags() -> List[str]:
    raw_tags = json.loads(os.environ.get("TAGS") or "[]")
    if not raw_tags:
        sys.exit("ERROR: TAGS is not set or empty")

    # only build tags from 0.24 on
    tags = []
    for tag in raw_tags:
        major, minor = tag.replace("v", "").split(".")[:2]
        if int(minor) >= 24 or int(major) > 0:
            tags.append(tag)
    return tags


def get_registry() -> str:
    registry = os.environ.get("REGISTRY", "").strip()
    if not registry:
        sys.exit("ERROR: REGISTRY is not set or empty")
    return registry


def get_releases(tags: List[str]) -> List[Dict]:
    """The published releases among tags, newest first."""
    headers = {}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"

    response = requests.get(RELEASES_URL, headers=headers, timeout=30)
    response.raise_for_status()
    return [r for r in response.json() if r["tag_name"] in tags and not r["draft"]]


def has_binaries(release: Dict) -> bool:
    uploaded = {a["name"] for a in release["assets"] if a["state"] == "uploaded"}
    tag = release["tag_name"]
    return all(f"{binary}-{tag}-linux-amd64" in uploaded for binary in BINARIES)


def minutes_since_published(release: Dict) -> float:
    published = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
    return (time.time() - published.timestamp()) / 60


def wait_for_binaries(tags: List[str]) -> Tuple[List[Dict], Set[str]]:
    """A release is published before its binaries are uploaded: wait for a new one's.

    Returns the releases, and the tags this run waited for.
    """
    wait_minutes = int(os.environ.get("WAIT_MINUTES") or 60)
    waited = set()
    while True:
        releases = get_releases(tags)
        pending = [
            r["tag_name"]
            for r in releases
            if not has_binaries(r) and minutes_since_published(r) < wait_minutes
        ]
        if not pending:
            return releases, waited
        waited.update(pending)
        print(f"Waiting for the binaries of {pending}", flush=True)
        time.sleep(60)


def image_exists(image: str) -> bool:
    args = ["docker", "buildx", "imagetools", "inspect", image]
    return subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def build(version_tag: str, docker_tags: List[str], registry: str) -> List[str]:
    """Build and push every image of one release. Returns the builds that failed."""
    use_cache = (os.environ.get("USE_CACHE") or "0").lower() not in ("0", "false")
    failed = []

    for dockerfile_path, image_name in IMAGES:
        targets = [f"{registry}/{image_name}:{tag}" for tag in docker_tags]

        # latest is always built; any other tag only where the registry lacks it
        if "latest" not in docker_tags:
            targets = [target for target in targets if not image_exists(target)]

        if not targets:
            print(f"Image {image_name} {docker_tags} already exists, skipping", flush=True)
            continue

        print(f"Building {dockerfile_path} (TAG={version_tag}): {targets}", flush=True)

        args = ["docker", "buildx", "build", ".", "-f", "Dockerfile", "--push"]
        args += ["--build-arg", f"TAG={version_tag}"]
        for target in targets:
            args += ["-t", target]
        if use_cache:
            args += ["--cache-from", "type=local,src=/tmp/.buildx-cache"]
            args += ["--cache-to", "type=local,dest=/tmp/.buildx-cache-new"]

        if subprocess.run(args, cwd=f"dockerfiles/{dockerfile_path}").returncode != 0:
            print(f"::error::Failed to build {image_name} for {version_tag}", flush=True)
            failed.append(f"{image_name} {version_tag}")

    return failed


def main():
    tags = get_tags()
    registry = get_registry()
    releases, waited = wait_for_binaries(tags)

    ready = [r for r in releases if has_binaries(r)]
    full = [r["tag_name"] for r in ready if not r["prerelease"]]
    pre_releases = [r["tag_name"] for r in ready if r["prerelease"]]

    failed = []
    for i, tag in enumerate(full):
        failed += build(tag, ["latest", tag] if i == 0 else [tag], registry)
    for tag in pre_releases:
        failed += build(tag, [f"prerelease-{tag}"], registry)

    missing = [r["tag_name"] for r in releases if not has_binaries(r)]
    for tag in missing:
        print(f"::warning::{tag} has no linux-amd64 binaries; its images are not built", flush=True)

    # an old release without binaries is a warning; one this run waited for is a failure
    gave_up = sorted(waited.intersection(missing))
    if failed or gave_up:
        sys.exit(f"ERROR: failed builds: {failed}; binaries that never arrived: {gave_up}")


if __name__ == "__main__":
    main()
