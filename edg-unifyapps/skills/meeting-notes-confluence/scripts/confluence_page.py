"""Create or update a Confluence page from a markdown file.

Usage:
  CF_USER=<email> CF_TOKEN=<api token> python confluence_page.py <file.md> --title "<page title>"
      [--space DTVM] [--parent-id 554172417] [--base https://easy-data-integration.atlassian.net/wiki]
      [--message "version note"]

The first line of the md (H1) is dropped from the body; the page title comes from --title
(default: the H1 text). Token is read only from the environment and never written anywhere.
"""
import argparse, base64, json, os, sys, urllib.error, urllib.parse, urllib.request

import markdown

ap = argparse.ArgumentParser()
ap.add_argument("md")
ap.add_argument("--title")
ap.add_argument("--space", default="DTVM")
ap.add_argument("--parent-id", default="554172417")  # "Meeting Notes" in DTVM
ap.add_argument("--base", default="https://easy-data-integration.atlassian.net/wiki")
ap.add_argument("--message", default="Updated meeting notes")
a = ap.parse_args()

if not os.environ.get("CF_USER") or not os.environ.get("CF_TOKEN"):
    sys.exit("Set CF_USER and CF_TOKEN environment variables")
AUTH = base64.b64encode(f"{os.environ['CF_USER']}:{os.environ['CF_TOKEN']}".encode()).decode()


def call(method, path, body=None):
    req = urllib.request.Request(a.base + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Basic " + AUTH, "Accept": "application/json",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode()[:1500]}")


lines = open(a.md, encoding="utf-8").read().split("\n")
title = a.title or lines[0].lstrip("# ").strip()
html = markdown.markdown("\n".join(lines[1:]), extensions=["tables", "fenced_code", "sane_lists"],
                         output_format="xhtml").replace("<table>", '<table data-layout="wide">')

q = urllib.parse.urlencode({"spaceKey": a.space, "title": title, "expand": "version"})
found = call("GET", f"/rest/api/content?{q}")["results"]

if found:
    pid, ver = found[0]["id"], found[0]["version"]["number"]
    # v2 PUT silently no-ops on this site; v1 works
    call("PUT", f"/rest/api/content/{pid}", {
        "id": pid, "type": "page", "title": title,
        "version": {"number": ver + 1, "message": a.message},
        "body": {"storage": {"value": html, "representation": "storage"}}})
    action = "updated"
else:
    res = call("POST", "/rest/api/content", {
        "type": "page", "title": title, "space": {"key": a.space},
        "ancestors": [{"id": a.parent_id}],
        "body": {"storage": {"value": html, "representation": "storage"}}})
    pid = res["id"]
    action = "created"

chk = call("GET", f"/rest/api/content/{pid}?expand=body.storage,version")
v = chk["body"]["storage"]["value"]
print(f"{action} page {pid} version {chk['version']['number']}")
print(a.base + chk["_links"]["webui"])
for s in ["Summary", "Action items", "Key discussion points", "Notepad"]:
    print(f"  {s}: {'ok' if s in v else 'MISSING'}")
