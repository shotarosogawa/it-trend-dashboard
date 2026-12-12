#!/usr/bin/env python3
"""Free-source collector: Qiita (interest + emerging tags) & GitHub (new & hot repos).

Uses only stdlib. Output: data/data.json (latest) + data/snapshots/<date>.json

Methodology notes (2026-12-13 review fixes):
 - Core-tag interest is a rolling 28-day total-count, so weekly runs are
   comparable regardless of the day of the month.
 - Emerging tags compare two equal 14-day windows. Each window is sampled
   day by day (newest 100 items per day) so every day in the window is
   covered equally instead of only the newest ~500 items overall.
 - A tag must have at least 3 distinct authors in the recent window, so a
   single author's series cannot look like a trend. Seasonal tags such as
   AdventCalendar* are excluded.
 - GitHub candidates are filtered before display: fork/star ratio, a
   non-empty description, owner account age >= 180 days, and at least 2
   contributors. Repos that cannot be verified are excluded, not shown.
   Set GITHUB_TOKEN (Actions does) to avoid unauthenticated rate limits.
"""
import collections
import datetime
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "it-trend-dashboard/0.2 (personal research)"}
ROOT = os.path.join(os.path.dirname(__file__), "..")
TODAY = datetime.date.today()

CORE_TAGS = ["Python", "生成AI", "AI", "TypeScript", "JavaScript", "Java", "Go", "Rust",
             "React", "AWS", "Kubernetes", "Flutter", "C#", "PHP", "Ruby"]

# Seasonal / event tags that spike every year and are not technology trends.
EXCLUDED_TAG_PATTERNS = [
    re.compile(r"advent\s*calendar", re.IGNORECASE),
    re.compile(r"^\d{4}年?$"),
]


def is_excluded_tag(tag):
    return any(p.search(tag) for p in EXCLUDED_TAG_PATTERNS)


def get_json(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r), dict(r.headers)


def get_total(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read(200)
        return int(r.headers.get("total-count", 0))


def qiita_tag_counts(start, end):
    """Total-count per core tag for items created in [start, end)."""
    out = {}
    for tag in CORE_TAGS:
        q = urllib.parse.quote(
            f"tag:{tag} created:>={start.isoformat()} created:<{end.isoformat()}")
        try:
            out[tag] = get_total(
                f"https://qiita.com/api/v2/items?page=1&per_page=1&query={q}")
        except Exception as e:
            print(f"warn qiita {tag}: {e}", file=sys.stderr)
        time.sleep(0.2)
    return out


def qiita_tag_freq_daily(start, end, per_day=100):
    """Sample the newest `per_day` items of each day in [start, end).

    Returns (freq, authors_by_tag, stats). Sampling per day keeps coverage
    uniform across the window; a single newest-first query would only reach
    the newest day or two.
    """
    freq = collections.Counter()
    authors_by_tag = collections.defaultdict(set)
    days_requested = (end - start).days
    days_succeeded = 0
    items_sampled = 0
    day = start
    while day < end:
        nxt = day + datetime.timedelta(days=1)
        q = urllib.parse.quote(
            f"created:>={day.isoformat()} created:<{nxt.isoformat()}")
        try:
            items, _ = get_json(
                f"https://qiita.com/api/v2/items?page=1&per_page={per_day}&query={q}")
            days_succeeded += 1
            items_sampled += len(items)
            for it in items:
                author = (it.get("user") or {}).get("id")
                for t in it.get("tags", []):
                    freq[t["name"]] += 1
                    if author:
                        authors_by_tag[t["name"]].add(author)
        except Exception as e:
            print(f"warn freq {day}: {e}", file=sys.stderr)
        time.sleep(0.2)
        day = nxt
    stats = {"days_requested": days_requested, "days_succeeded": days_succeeded,
             "items_sampled": items_sampled, "per_day_cap": per_day,
             "start": start.isoformat(), "end_exclusive": end.isoformat()}
    return freq, authors_by_tag, stats


def select_emerging(recent, recent_authors, prev,
                    min_new_count=8, min_rising_count=10,
                    min_authors=3, min_prev=3, min_ratio=2.0, limit=15):
    """Pick new / rising tags from equal-length window samples."""
    emerging, new_tags = [], []
    for tag, c in recent.most_common(500):
        if is_excluded_tag(tag):
            continue
        authors = len(recent_authors.get(tag, ()))
        if authors < min_authors:
            continue
        p = prev.get(tag, 0)
        if p == 0:
            if c >= min_new_count:
                new_tags.append({"tag": tag, "recent": c, "authors": authors})
        elif c >= min_rising_count and p >= min_prev and c / p >= min_ratio:
            emerging.append({"tag": tag, "recent": c, "prev": p,
                             "ratio": round(c / p, 1), "authors": authors})
    new_tags.sort(key=lambda x: (-x["authors"], -x["recent"]))
    emerging.sort(key=lambda x: (-x["ratio"], -x["recent"]))
    return emerging[:limit], new_tags[:limit]


def github_headers():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def basic_repo_filter(repo, min_fork_ratio=0.02):
    """Cheap checks from search results. Returns (ok, reason)."""
    stars = repo.get("stargazers_count") or 0
    forks = repo.get("forks_count") or 0
    if repo.get("archived") or repo.get("disabled"):
        return False, "archived_or_disabled"
    if not (repo.get("description") or "").strip():
        return False, "no_description"
    if stars <= 0 or forks / stars < min_fork_ratio:
        return False, "low_fork_ratio"
    return True, ""


def verify_repo(repo, headers, owner_cache, min_owner_age_days=180):
    """Owner-age and contributor checks. Returns (ok, reason, details)."""
    owner = (repo.get("owner") or {}).get("login", "")
    details = {}
    try:
        if owner not in owner_cache:
            user, _ = get_json(f"https://api.github.com/users/{owner}", headers)
            owner_cache[owner] = user.get("created_at", "")[:10]
        owner_created = owner_cache[owner]
        details["owner_created"] = owner_created
        created = datetime.date.fromisoformat(owner_created)
        if (TODAY - created).days < min_owner_age_days:
            return False, "owner_account_too_new", details
    except Exception as e:
        print(f"warn github owner {owner}: {e}", file=sys.stderr)
        return False, "owner_unverified", details
    try:
        contributors, _ = get_json(
            f"https://api.github.com/repos/{repo['full_name']}/contributors"
            "?per_page=2&anon=1", headers)
        count = len(contributors) if isinstance(contributors, list) else 0
        details["contributors_sampled"] = count
        if count < 2:
            return False, "single_contributor", details
    except Exception as e:
        print(f"warn github contributors {repo['full_name']}: {e}", file=sys.stderr)
        return False, "contributors_unverified", details
    return True, "", details


# Rule-based categories for the overview column. Matched against topics,
# name and description; a repo can carry up to 3. This is a reading aid,
# not a verified classification.
CATEGORY_RULES = [
    ("AIエージェント", ["ai-agent", "ai agents", "agent-harness", "agent-skills",
                        "coding-agent", "claude-code", "codex", "mcp"]),
    ("LLM・AI基盤", ["llm", "machine-learning", "transformer", "bare-metal", "gpu"]),
    ("Rust移行・最適化", ["rewrite", "porting", "migration", "optimization",
                          "profiler", "performance"]),
    ("OS・仮想化", ["kernel", "virtual-machine", "wasm", "webassembly",
                    "operating system", "xnu", "runtime"]),
    ("ゲーム開発", ["game", "unity", "unreal", "threejs"]),
    ("3D・CAD", ["3d", "cad", "gltf", "modeling", "blender"]),
    ("開発ツール", ["developer-tools", "cli", "devtools", "tooling"]),
    ("デスクトップアプリ", ["taskbar", "tray app", "desktop", "windows 10/11"]),
    ("ネットワーク／要警戒", ["credential", "password", "firmware", "router",
                              "凭据", "密码", "固件"]),
]


def classify_repo(name, description, topics):
    haystack = " ".join([name, description or "", " ".join(topics or [])]).lower()
    cats = [label for label, keys in CATEGORY_RULES
            if any(k in haystack for k in keys)]
    return cats[:3] or ["その他"]


def repo_languages(repo, headers, top=3):
    """Top languages by byte share, e.g. [{'name': 'Rust', 'pct': 71}]."""
    try:
        langs, _ = get_json(repo["languages_url"], headers)
    except Exception as e:
        print(f"warn github languages {repo['full_name']}: {e}", file=sys.stderr)
        return []
    total = sum(langs.values()) or 1
    return [{"name": k, "pct": round(v / total * 100)}
            for k, v in sorted(langs.items(), key=lambda x: -x[1])[:top]]


def github_new_hot(limit=12, verify_candidates=25):
    since = (TODAY - datetime.timedelta(days=30)).isoformat()
    q = urllib.parse.quote(f"created:>={since} stars:>=200")
    headers = github_headers()
    try:
        data, _ = get_json(
            "https://api.github.com/search/repositories"
            f"?q={q}&sort=stars&order=desc&per_page=50", headers)
    except Exception as e:
        print(f"warn github search: {e}", file=sys.stderr)
        return [], {"candidates": 0, "excluded": {}, "error": str(e)}
    items = data.get("items", [])
    excluded = collections.Counter()
    kept, owner_cache, verified_attempts = [], {}, 0
    for r in items:
        if len(kept) >= limit or verified_attempts >= verify_candidates:
            break
        ok, reason = basic_repo_filter(r)
        if not ok:
            excluded[reason] += 1
            continue
        verified_attempts += 1
        ok, reason, details = verify_repo(r, headers, owner_cache)
        if not ok:
            excluded[reason] += 1
            continue
        topics = (r.get("topics") or [])[:8]
        description = (r.get("description") or "")[:220]
        kept.append({
            "name": r["full_name"], "stars": r["stargazers_count"],
            "forks": r["forks_count"],
            "fork_ratio": round(r["forks_count"] / max(r["stargazers_count"], 1), 3),
            "language": r.get("language"), "created": r["created_at"][:10],
            "description": description,
            "topics": topics,
            "languages": repo_languages(r, headers),
            "license": (r.get("license") or {}).get("spdx_id"),
            "categories": classify_repo(r["full_name"], description, topics),
            "url": r["html_url"], "verified": True, **details,
        })
    meta = {"candidates": len(items), "excluded": dict(excluded),
            "criteria": "fork/star>=0.02, description required, "
                        "owner account >=180 days, contributors>=2"}
    return kept, meta


def main():
    end = TODAY + datetime.timedelta(days=1)  # exclusive upper bound
    rolling_start = end - datetime.timedelta(days=28)
    recent_start = end - datetime.timedelta(days=14)
    prev_start = recent_start - datetime.timedelta(days=14)
    recent, recent_authors, recent_stats = qiita_tag_freq_daily(recent_start, end)
    prev, _prev_authors, prev_stats = qiita_tag_freq_daily(prev_start, recent_start)
    emerging, new_tags = select_emerging(recent, recent_authors, prev)
    repos, repo_meta = github_new_hot()
    data = {
        "generated_at": TODAY.isoformat(),
        "qiita_counts_rolling_28d": qiita_tag_counts(rolling_start, end),
        "qiita_window": {
            "recent_days": 14, "prev_days": 14,
            "sampling": "newest 100 items per day, each day in window",
            "recent_stats": recent_stats, "prev_stats": prev_stats,
            "sample_recent_tags": dict(recent.most_common(50)),
        },
        "emerging_tags_rising": emerging,
        "emerging_tags_new": new_tags,
        "github_new_hot_repos": repos,
        "github_filter": repo_meta,
    }
    os.makedirs(os.path.join(ROOT, "data", "snapshots"), exist_ok=True)
    with open(os.path.join(ROOT, "data", "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(os.path.join(ROOT, "data", "snapshots", f"{TODAY.isoformat()}.json"),
              "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("wrote data.json:", {k: (len(v) if isinstance(v, (list, dict)) else v)
                               for k, v in data.items()})


if __name__ == "__main__":
    main()
