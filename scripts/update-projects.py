import html
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OWNER = "oMoath"
LIMIT = 6
START = "<!-- projects:start -->"
END = "<!-- projects:end -->"


def repositories():
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "omoath-profile"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    result = []
    page = 1
    while True:
        url = f"https://api.github.com/users/{OWNER}/repos?type=owner&sort=pushed&per_page=100&page={page}"
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            batch = json.load(response)
        result.extend(batch)
        if len(batch) < 100:
            return result
        page += 1


def cell(value):
    return html.escape(" ".join((value or "").split())).replace("|", "&#124;")


def render(repos):
    selected = [
        repo for repo in repos
        if not any(repo.get(flag) for flag in ("fork", "archived", "private", "disabled"))
        and repo["owner"]["login"].lower() == OWNER.lower()
        and repo["name"].lower() != OWNER.lower()
    ]
    selected.sort(key=lambda repo: (repo.get("pushed_at") or "", repo["name"]), reverse=True)
    if not selected:
        return "New projects will appear here."
    rows = ["| Project | About | Language |", "| :--- | :--- | :--- |"]
    for repo in selected[:LIMIT]:
        url = f"https://github.com/{OWNER}/{repo['name']}"
        link = f'<a href="{html.escape(url, quote=True)}">{cell(repo["name"])}</a>'
        rows.append(f"| {link} | {cell(repo.get('description')) or '&mdash;'} | {cell(repo.get('language')) or '&mdash;'} |")
    return "\n".join(rows)


def main():
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("README must contain one projects marker pair")
    start = text.index(START) + len(START)
    end = text.index(END)
    if start > end:
        raise ValueError("Projects markers are reversed")
    updated = text[:start] + "\n\n" + render(repositories()) + "\n\n" + text[end:]
    if updated != text:
        readme.write_text(updated, encoding="utf-8")
        print("Projects updated.")
    else:
        print("Projects are up to date.")


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        raise SystemExit(f"GitHub returned HTTP {error.code}; README was not changed.") from None
