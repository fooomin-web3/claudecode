#!/usr/bin/env python3
"""Create or update WordPress posts via the REST API.

Reads credentials from environment variables so nothing is committed to git.
Required env vars per site (set in .claude/settings.local.json or account-level
Claude Code settings):

  Site A (misonofarmersclub):
    WP_SITE_A_URL, WP_SITE_A_USER, WP_SITE_A_APP_PASS
  Site B (cryptovalley):
    WP_SITE_B_URL, WP_SITE_B_USER, WP_SITE_B_APP_PASS

Usage:
  python3 scripts/wp_post.py --site A --title "..." --content-file post.md --status draft
  python3 scripts/wp_post.py --site B --title "..." --content "本文" --status publish
  python3 scripts/wp_post.py --site A --list               # list recent posts
  python3 scripts/wp_post.py --site A --check              # verify credentials
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from base64 import b64encode
from pathlib import Path
from urllib import request, error, parse


SITES = {
    "A": {
        "url_env": "WP_SITE_A_URL",
        "user_env": "WP_SITE_A_USER",
        "pass_env": "WP_SITE_A_APP_PASS",
        "label": "misonofarmersclub",
    },
    "B": {
        "url_env": "WP_SITE_B_URL",
        "user_env": "WP_SITE_B_USER",
        "pass_env": "WP_SITE_B_APP_PASS",
        "label": "cryptovalley",
    },
}


def resolve_site(site_key: str) -> tuple[str, str, str, str]:
    site = SITES.get(site_key.upper())
    if site is None:
        sys.exit(f"Unknown site '{site_key}'. Use A or B.")
    url = os.environ.get(site["url_env"], "").rstrip("/")
    user = os.environ.get(site["user_env"], "")
    app_pass = os.environ.get(site["pass_env"], "")
    missing = [
        name for name, val in (
            (site["url_env"], url),
            (site["user_env"], user),
            (site["pass_env"], app_pass),
        ) if not val
    ]
    if missing:
        sys.exit(
            "Missing env vars: " + ", ".join(missing)
            + "\nSet them in .claude/settings.local.json (gitignored) "
              "or in your Claude Code account settings."
        )
    return site["label"], url, user, app_pass


def auth_header(user: str, app_pass: str) -> str:
    token = b64encode(f"{user}:{app_pass.replace(' ', '')}".encode()).decode()
    return f"Basic {token}"


def api_call(method: str, endpoint: str, auth: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = request.Request(endpoint, data=data, method=method)
    req.add_header("Authorization", auth)
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "claude-code-wp-post/1.0")
    try:
        with request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode()
            return json.loads(body) if body else {}
    except error.HTTPError as e:
        body = e.read().decode(errors="replace")
        sys.exit(f"HTTP {e.code} from {endpoint}:\n{body}")
    except error.URLError as e:
        sys.exit(f"Network error reaching {endpoint}: {e.reason}")


def cmd_check(label: str, base: str, auth: str) -> None:
    me = api_call("GET", f"{base}/wp-json/wp/v2/users/me?context=edit", auth)
    print(f"[{label}] Authenticated as: {me.get('name')} (id={me.get('id')}, roles={me.get('roles')})")


def cmd_list(label: str, base: str, auth: str, per_page: int = 5) -> None:
    posts = api_call(
        "GET",
        f"{base}/wp-json/wp/v2/posts?per_page={per_page}&status=any&context=edit",
        auth,
    )
    print(f"[{label}] Recent {len(posts)} posts:")
    for p in posts:
        print(f"  - #{p['id']:<6} [{p['status']:<8}] {p['title']['rendered']}")


def cmd_create(
    label: str, base: str, auth: str,
    title: str, content: str, status: str,
    categories: list[int] | None, tags: list[int] | None,
    excerpt: str | None, slug: str | None,
) -> None:
    payload: dict = {"title": title, "content": content, "status": status}
    if categories:
        payload["categories"] = categories
    if tags:
        payload["tags"] = tags
    if excerpt:
        payload["excerpt"] = excerpt
    if slug:
        payload["slug"] = slug
    result = api_call("POST", f"{base}/wp-json/wp/v2/posts", auth, payload)
    print(f"[{label}] Created post #{result['id']} ({result['status']})")
    print(f"  Edit: {base}/wp-admin/post.php?post={result['id']}&action=edit")
    print(f"  View: {result.get('link')}")


def cmd_update(
    label: str, base: str, auth: str, post_id: int,
    title: str | None, content: str | None, status: str | None,
) -> None:
    payload: dict = {}
    if title is not None:
        payload["title"] = title
    if content is not None:
        payload["content"] = content
    if status is not None:
        payload["status"] = status
    if not payload:
        sys.exit("Nothing to update. Provide --title, --content/--content-file, or --status.")
    result = api_call("POST", f"{base}/wp-json/wp/v2/posts/{post_id}", auth, payload)
    print(f"[{label}] Updated post #{result['id']} ({result['status']})")


def int_list(raw: str | None) -> list[int] | None:
    if not raw:
        return None
    return [int(x) for x in raw.split(",") if x.strip()]


def main() -> None:
    p = argparse.ArgumentParser(description="WordPress post helper")
    p.add_argument("--site", required=True, choices=["A", "B", "a", "b"],
                   help="A = misonofarmersclub, B = cryptovalley")
    p.add_argument("--check", action="store_true", help="Verify credentials and exit")
    p.add_argument("--list", action="store_true", help="List recent posts and exit")
    p.add_argument("--update", type=int, metavar="POST_ID", help="Update an existing post by ID")
    p.add_argument("--title")
    p.add_argument("--content", help="Post body (HTML or Gutenberg blocks)")
    p.add_argument("--content-file", help="Read post body from a file")
    p.add_argument("--status", default="draft",
                   choices=["draft", "publish", "pending", "private", "future"])
    p.add_argument("--categories", help="Comma-separated category IDs")
    p.add_argument("--tags", help="Comma-separated tag IDs")
    p.add_argument("--excerpt")
    p.add_argument("--slug")
    args = p.parse_args()

    label, base, user, app_pass = resolve_site(args.site)
    auth = auth_header(user, app_pass)

    if args.check:
        cmd_check(label, base, auth)
        return
    if args.list:
        cmd_list(label, base, auth)
        return

    content = args.content
    if args.content_file:
        content = Path(args.content_file).read_text(encoding="utf-8")

    if args.update:
        cmd_update(label, base, auth, args.update, args.title, content, args.status)
        return

    if not args.title or content is None:
        sys.exit("--title and --content (or --content-file) are required to create a post.")
    cmd_create(
        label, base, auth, args.title, content, args.status,
        int_list(args.categories), int_list(args.tags),
        args.excerpt, args.slug,
    )


if __name__ == "__main__":
    main()
