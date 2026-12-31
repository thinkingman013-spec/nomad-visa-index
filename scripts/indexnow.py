#!/usr/bin/env python3
"""Ping IndexNow with sitemap URLs that changed since the previous deploy."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE_URL = "https://thinkingman013-spec.github.io/nomad-visa-index"
HOST = "thinkingman013-spec.github.io"
ENDPOINT = "https://api.indexnow.org/indexnow"


def load_key() -> str:
    config = json.loads((ROOT / "data" / "site-config.json").read_text(encoding="utf-8"))
    key = (config.get("indexNowKey") or "").strip()
    if not key:
        raise SystemExit("site-config.json is missing indexNowKey")
    key_file = ROOT / f"{key}.txt"
    if not key_file.exists() or key_file.read_text(encoding="utf-8").strip() != key:
        raise SystemExit(f"IndexNow key file is missing or does not match: {key_file.name}")
    return key


def sitemap_urls(xml_text: str) -> list[str]:
    return re.findall(r"<loc>(.*?)</loc>", xml_text)


def git_show(ref: str, path: str) -> str | None:
    try:
        return subprocess.check_output(
            ["git", "show", f"{ref}:{path}"],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except subprocess.CalledProcessError:
        return None


def changed_urls(full: bool) -> list[str]:
    current = sitemap_urls((ROOT / "sitemap.xml").read_text(encoding="utf-8"))
    if full:
        return current
    previous_xml = git_show("HEAD~1", "sitemap.xml")
    if previous_xml is None:
        return current
    previous = set(sitemap_urls(previous_xml))
    current_set = set(current)
    changed = sorted((current_set - previous) | (previous - current_set))
    # Also submit URLs whose generated HTML changed, even if the URL stayed the same.
    diff = subprocess.check_output(
        ["git", "diff", "--name-only", "HEAD~1", "HEAD"],
        cwd=ROOT,
        text=True,
    )
    for name in diff.splitlines():
        if name == "index.html":
            changed.append(SITE_URL + "/")
        elif name.endswith("/index.html"):
            changed.append(SITE_URL + "/" + name[: -len("index.html")])
        elif name.endswith(".html") and name != "404.html":
            changed.append(SITE_URL + "/" + name)
    # Keep sitemap order and drop duplicates.
    ordered = []
    seen = set()
    for url in current + changed:
        if url in seen:
            continue
        if url in current_set or url in previous:
            seen.add(url)
            ordered.append(url)
    return ordered


def wait_for_live(key: str, timeout: int = 180) -> None:
    key_url = f"{SITE_URL}/{key}.txt"
    deadline = time.time() + timeout
    last_error = "not checked"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(key_url, timeout=20) as response:
                body = response.read().decode("utf-8").strip()
                if response.status == 200 and body == key:
                    return
                last_error = f"unexpected key file response {response.status}"
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)
        time.sleep(10)
    raise SystemExit(f"Timed out waiting for live IndexNow key file: {last_error}")


def ping(key: str, urls: list[str]) -> int:
    payload = {
        "host": HOST,
        "key": key,
        "keyLocation": f"{SITE_URL}/{key}.txt",
        "urlList": urls,
    }
    request = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status = response.status
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        status = exc.code
        body = exc.read().decode("utf-8", "replace")
    print(f"IndexNow HTTP {status}")
    if body:
        print(body)
    if status not in {200, 202}:
        raise SystemExit(f"IndexNow ping failed with HTTP {status}")
    return status


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="Submit every sitemap URL")
    parser.add_argument("--wait", action="store_true", help="Wait until the key file is live")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    key = load_key()
    urls = changed_urls(args.full)
    print(f"IndexNow URL count: {len(urls)}")
    if args.dry_run:
        for url in urls:
            print(url)
        return
    if not urls:
        print("No changed URLs to submit")
        return
    if args.wait:
        wait_for_live(key)
    ping(key, urls)


if __name__ == "__main__":
    main()
