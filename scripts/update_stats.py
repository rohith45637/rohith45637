"""Regenerate Obsidian Copper GitHub stats SVGs using native GitHub APIs."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
GITHUB_API = "https://api.github.com"
GRAPHQL_API = "https://api.github.com/graphql"


def github_get_json(url: str, token: str | None) -> tuple[object, str | None]:
    """Fetch JSON from GitHub REST API and return parsed payload + next Link URL."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "obsidian-copper-profile-updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
        link_header = resp.headers.get("Link", "")

    next_url = None
    for part in link_header.split(","):
        if 'rel="next"' in part:
            start = part.find("<")
            end = part.find(">")
            if start != -1 and end != -1:
                next_url = part[start + 1 : end]
                break
    return payload, next_url


def fetch_all_owned_repos(username: str, token: str | None) -> list[dict]:
    """Fetch all non-fork public repositories owned by username."""
    repos: list[dict] = []
    url: str | None = f"{GITHUB_API}/users/{username}/repos?per_page=100&type=owner"
    while url:
        page, url = github_get_json(url, token)
        if not isinstance(page, list):
            break
        for repo in page:
            if not repo.get("fork", False):
                repos.append(repo)
    return repos


def fetch_graphql_contributions(username: str, token: str) -> dict | None:
    """Query native GitHub GraphQL API for contribution totals using GITHUB_TOKEN."""
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          totalCommitContributions
          totalRepositoryContributions
          restrictedContributionsCount
          totalPullRequestContributions
          totalIssueContributions
          contributionCalendar {
            totalContributions
          }
        }
      }
    }
    """
    body = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_API,
        data=body,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "obsidian-copper-profile-updater",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("errors"):
        return None
    user = (data.get("data") or {}).get("user")
    if not user:
        return None
    return user.get("contributionsCollection")


def render_stats_svg(
    username: str,
    public_repos: int,
    owned_count: int,
    fork_repo_count: int,
    gists: int,
    stars: int,
    repo_forks: int,
    followers: int,
    following: int,
    created_date: str,
    contributions_text: str,
    contributions_sub: str,
    status_line: str,
    source_badge: str,
) -> str:
    """Render Obsidian Copper 3-color stats-card.svg."""
    u_upper = escape(username.upper())
    contrib_color = "#E5E7EB" if contributions_text[0].isdigit() else "#C58B62"
    contrib_size = "36" if len(contributions_text) <= 8 else "28"
    contrib_y = "148" if contrib_size == "36" else "146"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 280" width="100%" role="img" aria-labelledby="stats-title stats-desc">
  <title id="stats-title">Rohith S. — Verified GitHub Statistics</title>
  <desc id="stats-desc">Obsidian Copper 3D Bento summary of verified public GitHub metrics for @{escape(username)}.</desc>

  <!-- Full-bleed solid Obsidian canvas -->
  <rect x="0" y="0" width="1200" height="280" fill="#151515"/>

  <!-- Outer Layered 3D Frame -->
  <rect x="24" y="22" width="1156" height="240" rx="14" fill="#151515" stroke="#C58B62" stroke-width="1.75"/>
  <rect x="16" y="14" width="1156" height="240" rx="14" fill="#151515" stroke="#C58B62" stroke-width="2.5"/>
  <rect x="16" y="34" width="5" height="200" fill="#C58B62"/>

  <!-- Header Row -->
  <text x="40" y="48" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12.5" font-weight="600" fill="#C58B62">GITHUB STATISTICS // @{u_upper}</text>
  <rect x="938" y="28" width="212" height="28" rx="6" fill="#151515" stroke="#C58B62" stroke-width="1.5"/>
  <text x="1044" y="46.5" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" font-weight="600" fill="#C58B62">{escape(source_badge)}</text>
  <line x1="40" y1="64" x2="1150" y2="64" stroke="#C58B62" stroke-width="1.25"/>

  <!-- Sub-Card 1: Public Repositories -->
  <rect x="44" y="84" width="262" height="122" rx="10" fill="#151515" stroke="#C58B62" stroke-width="1.5"/>
  <rect x="38" y="78" width="262" height="122" rx="10" fill="#151515" stroke="#C58B62" stroke-width="2"/>
  <text x="56" y="102" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" font-weight="600" fill="#C58B62">PUBLIC REPOSITORIES</text>
  <text x="56" y="148" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-size="36" font-weight="700" fill="#E5E7EB">{public_repos}</text>
  <text x="56" y="178" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" fill="#E5E7EB">{owned_count} Owned • {fork_repo_count} Forks • {gists} Gists</text>

  <!-- Sub-Card 2: Stars & Repo Forks -->
  <rect x="322" y="84" width="262" height="122" rx="10" fill="#151515" stroke="#C58B62" stroke-width="1.5"/>
  <rect x="316" y="78" width="262" height="122" rx="10" fill="#151515" stroke="#C58B62" stroke-width="2"/>
  <text x="334" y="102" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" font-weight="600" fill="#C58B62">STARS / REPO FORKS</text>
  <text x="334" y="148" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-size="36" font-weight="700" fill="#E5E7EB">{stars} / {repo_forks}</text>
  <text x="334" y="178" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" fill="#E5E7EB">{stars} Stars • {repo_forks} Repo Forks</text>

  <!-- Sub-Card 3: Profile Reach & Tenure -->
  <rect x="600" y="84" width="262" height="122" rx="10" fill="#151515" stroke="#C58B62" stroke-width="1.5"/>
  <rect x="594" y="78" width="262" height="122" rx="10" fill="#151515" stroke="#C58B62" stroke-width="2"/>
  <text x="612" y="102" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" font-weight="600" fill="#C58B62">FOLLOWERS / FOLLOWING</text>
  <text x="612" y="148" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-size="36" font-weight="700" fill="#E5E7EB">{followers} / {following}</text>
  <text x="612" y="178" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" fill="#E5E7EB">Joined GitHub: {escape(created_date)}</text>

  <!-- Sub-Card 4: GraphQL Contributions -->
  <rect x="878" y="84" width="268" height="122" rx="10" fill="#151515" stroke="#C58B62" stroke-width="1.5"/>
  <rect x="872" y="78" width="268" height="122" rx="10" fill="#151515" stroke="#C58B62" stroke-width="2"/>
  <text x="890" y="102" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" font-weight="600" fill="#C58B62">GRAPHQL CONTRIBUTIONS (12M)</text>
  <text x="890" y="{contrib_y}" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-size="{contrib_size}" font-weight="700" fill="{contrib_color}">{escape(contributions_text)}</text>
  <text x="890" y="178" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" fill="#E5E7EB">{escape(contributions_sub)}</text>

  <!-- Status Footer Strip -->
  <rect x="38" y="216" width="1108" height="24" rx="5" fill="#151515" stroke="#C58B62" stroke-width="1.25"/>
  <text x="52" y="232" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" font-weight="500" fill="#E5E7EB">{escape(status_line)}</text>
</svg>
"""


def render_languages_svg(
    repo_count: int,
    top_langs: list[tuple[str, int, float]],
    other_langs: list[str],
    badge_label: str,
    footer_note: str,
) -> str:
    """Render Obsidian Copper 3-color top-languages.svg for top 5 languages."""
    track_w = 740
    row_ys = [80, 110, 140, 170, 200]
    rows_svg: list[str] = []

    for idx, (lang, byte_count, pct) in enumerate(top_langs[:5]):
        y = row_ys[idx]
        fill_w = max(4, round((pct / 100.0) * track_w)) if byte_count > 0 else 0
        rows_svg.append(
            f'  <text x="40" y="{y + 14}" font-family="system-ui, -apple-system, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif" font-size="14.5" font-weight="700" fill="#E5E7EB">{escape(lang)}</text>\n'
            f'  <rect x="190" y="{y}" width="{track_w}" height="16" rx="4" fill="#151515" stroke="#C58B62" stroke-width="1.25"/>\n'
            f'  <rect x="190" y="{y}" width="{fill_w}" height="16" rx="4" fill="#C58B62"/>\n'
            f'  <text x="954" y="{y + 13}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="13" font-weight="700" fill="#C58B62">{pct:.2f}%</text>\n'
            f'  <text x="1150" y="{y + 13}" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12" fill="#E5E7EB">{byte_count:,} B</text>'
        )

    other_txt = f"also detected: {', '.join(other_langs)}" if other_langs else "all public repositories"
    full_footer = f"{footer_note} ({other_txt})"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 280" width="100%" role="img" aria-labelledby="langs-title langs-desc">
  <title id="langs-title">Rohith S. — Verified Top Languages</title>
  <desc id="langs-desc">Obsidian Copper language breakdown across {repo_count} public repositories.</desc>

  <!-- Full-bleed solid Obsidian canvas -->
  <rect x="0" y="0" width="1200" height="280" fill="#151515"/>

  <!-- Outer Layered 3D Frame -->
  <rect x="24" y="22" width="1156" height="240" rx="14" fill="#151515" stroke="#C58B62" stroke-width="1.75"/>
  <rect x="16" y="14" width="1156" height="240" rx="14" fill="#151515" stroke="#C58B62" stroke-width="2.5"/>
  <rect x="16" y="34" width="5" height="200" fill="#C58B62"/>

  <!-- Header Row -->
  <text x="40" y="48" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12.5" font-weight="600" fill="#C58B62">TOP LANGUAGES // PUBLIC REPOSITORIES ({repo_count})</text>
  <rect x="920" y="28" width="230" height="28" rx="6" fill="#151515" stroke="#C58B62" stroke-width="1.5"/>
  <text x="1035" y="46.5" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" font-weight="600" fill="#C58B62">{escape(badge_label)}</text>
  <line x1="40" y1="64" x2="1150" y2="64" stroke="#C58B62" stroke-width="1.25"/>

{chr(10).join(rows_svg)}

  <!-- Footer Note -->
  <text x="40" y="242" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" fill="#C58B62">{escape(full_footer)}</text>
</svg>
"""


def update_from_github(username: str, token: str | None, out_dir: Path, dry_run: bool) -> None:
    """Fetch live GitHub REST/GraphQL data and regenerate SVG cards."""
    profile, _ = github_get_json(f"{GITHUB_API}/users/{username}", token)
    if not isinstance(profile, dict):
        raise RuntimeError("Unexpected GitHub user API response")

    repos = fetch_all_owned_repos(username, token)
    stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    repo_forks = sum(int(r.get("forks_count", 0)) for r in repos)

    lang_totals: dict[str, int] = {}
    for repo in repos:
        lang_url = repo.get("languages_url")
        if not lang_url:
            continue
        langs, _ = github_get_json(lang_url, token)
        if isinstance(langs, dict):
            for k, v in langs.items():
                lang_totals[k] = lang_totals.get(k, 0) + int(v)

    total_bytes = sum(lang_totals.values()) or 1
    sorted_langs = sorted(lang_totals.items(), key=lambda item: (-item[1], item[0]))
    top_langs = [(k, v, round(v / total_bytes * 100.0, 2)) for k, v in sorted_langs[:5]]
    other_langs = [k for k, _ in sorted_langs[5:]]

    contrib = fetch_graphql_contributions(username, token) if token else None
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if contrib:
        cal_total = (contrib.get("contributionCalendar") or {}).get("totalContributions", 0)
        commits = contrib.get("totalCommitContributions", 0)
        repo_contribs = contrib.get("totalRepositoryContributions", 0)
        prs = contrib.get("totalPullRequestContributions", 0)
        issues = contrib.get("totalIssueContributions", 0)
        contributions_text = str(cal_total)
        contributions_sub = f"{commits} Commits • {repo_contribs} Repo Contribs"
        status_line = (
            f"VERIFIED ({now_str}): {cal_total} 12m GraphQL contributions "
            f"({commits} commits, {repo_contribs} repo contribs, {prs} PRs, {issues} issues)."
        )
    else:
        contributions_text = "Pending Sync"
        contributions_sub = "Populates via GitHub Action"
        status_line = f"REST SYNC: {now_str} • Live GraphQL totals populate when run with GITHUB_TOKEN."

    created_date = str(profile.get("created_at", ""))[:10] or "N/A"
    stats_svg = render_stats_svg(
        username=username,
        public_repos=int(profile.get("public_repos", len(repos))),
        owned_count=len(repos),
        fork_repo_count=0,
        gists=int(profile.get("public_gists", 0)),
        stars=stars,
        repo_forks=repo_forks,
        followers=int(profile.get("followers", 0)),
        following=int(profile.get("following", 0)),
        created_date=created_date,
        contributions_text=contributions_text,
        contributions_sub=contributions_sub,
        status_line=status_line,
        source_badge="NATIVE API SYNC",
    )
    langs_svg = render_languages_svg(
        repo_count=len(repos),
        top_langs=top_langs,
        other_langs=other_langs,
        badge_label="GITHUB REST API",
        footer_note=f"Live byte totals across {len(repos)} owned public repos • Updated {now_str}",
    )

    if dry_run:
        print(f"[dry-run] Would write {out_dir / 'stats-card.svg'} and {out_dir / 'top-languages.svg'}")
        print(f"          public_repos={profile.get('public_repos')} stars={stars} forks={repo_forks} top={top_langs}")
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "stats-card.svg").write_text(stats_svg, encoding="utf-8")
    (out_dir / "top-languages.svg").write_text(langs_svg, encoding="utf-8")
    print(f"Updated stats-card.svg and top-languages.svg in {out_dir}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Update Obsidian Copper GitHub stats SVGs.")
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", "rohith45637"))
    parser.add_argument("--out-dir", type=Path, default=ASSETS_DIR)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    try:
        update_from_github(args.username, token, args.out_dir, args.dry_run)
    except urllib.error.URLError as exc:
        print(f"GitHub API request failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
