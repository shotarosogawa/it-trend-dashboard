#!/usr/bin/env python3
"""Free-source collector: Qiita (interest + emerging tags) & GitHub (new & hot repos).
Uses only stdlib. Unauthenticated APIs (rate limits are fine for weekly runs).
Output: data/data.json (latest) + data/snapshots/<date>.json
Emerging logic:
 - emerging_tags: tag frequency in the recent window vs the previous window.
   new = not seen in previous window sample; rising = >=2x and count>=5.
 - new_hot_repos: GitHub repos created in the last 30 days, sorted by stars.
"""
import json, urllib.request, urllib.parse, datetime, os, collections, sys

UA = {"User-Agent": "it-trend-dashboard/0.1 (personal research)"}
ROOT = os.path.join(os.path.dirname(__file__), "..")
TODAY = datetime.date.today()

def get_json(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r), dict(r.headers)

def get_total(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read(200)
        return int(r.headers.get("total-count", 0))

CORE_TAGS = ["Python", "生成AI", "AI", "TypeScript", "JavaScript", "Java", "Go", "Rust",
             "React", "AWS", "Kubernetes", "Flutter", "C#", "PHP", "Ruby"]

def qiita_tag_counts(since):
    out = {}
    for tag in CORE_TAGS:
        q = urllib.parse.quote(f"tag:{tag} created:>={since.isoformat()}")
        try:
            out[tag] = get_total(f"https://qiita.com/api/v2/items?page=1&per_page=1&query={q}")
        except Exception as e:
            print(f"warn qiita {tag}: {e}", file=sys.stderr)
    return out

def qiita_tag_freq(start, end, pages=5):
    """Sample items in [start, end) and count tags."""
    q = urllib.parse.quote(f"created:>={start.isoformat()} created:<{end.isoformat()}")
    freq, authors = collections.Counter(), collections.Counter()
    for page in range(1, pages + 1):
        try:
            items, _ = get_json(f"https://qiita.com/api/v2/items?page={page}&per_page=100&query={q}")
        except Exception as e:
            print(f"warn freq p{page}: {e}", file=sys.stderr); break
        if not items: break
        for it in items:
            for t in it.get("tags", []):
                freq[t["name"]] += 1
            if it.get("user"): authors[it["user"]["id"]] += 1
        if len(items) < 100: break
    return freq

def github_new_hot():
    since = (TODAY - datetime.timedelta(days=30)).isoformat()
    q = urllib.parse.quote(f"created:>={since} stars:>=200")
    try:
        data, _ = get_json(f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page=20")
        return [{"name": r["full_name"], "stars": r["stargazers_count"], "forks": r["forks_count"],
                 "language": r.get("language"), "created": r["created_at"][:10],
                 "description": (r.get("description") or "")[:140], "url": r["html_url"]}
                for r in data.get("items", [])]
    except Exception as e:
        print(f"warn github: {e}", file=sys.stderr); return []

def main():
    month_start = TODAY.replace(day=1)
    recent_start, prev_start = TODAY - datetime.timedelta(days=14), TODAY - datetime.timedelta(days=60)
    recent = qiita_tag_freq(recent_start, TODAY + datetime.timedelta(days=1))
    prev = qiita_tag_freq(prev_start, recent_start)
    emerging, new_tags = [], []
    for tag, c in recent.most_common(300):
        p = prev.get(tag, 0)
        if c < 5: continue
        if p == 0: new_tags.append({"tag": tag, "recent": c})
        elif c / max(p, 1) >= 2.0: emerging.append({"tag": tag, "recent": c, "prev": p, "ratio": round(c / p, 1)})
    data = {
        "generated_at": TODAY.isoformat(),
        "qiita_counts_since_month_start": qiita_tag_counts(month_start),
        "qiita_window": {"recent_days": 14, "sample_recent_tags": dict(recent.most_common(50))},
        "emerging_tags_rising": sorted(emerging, key=lambda x: -x["ratio"])[:15],
        "emerging_tags_new": new_tags[:15],
        "github_new_hot_repos": github_new_hot(),
    }
    os.makedirs(os.path.join(ROOT, "data", "snapshots"), exist_ok=True)
    with open(os.path.join(ROOT, "data", "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(os.path.join(ROOT, "data", "snapshots", f"{TODAY.isoformat()}.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("wrote data.json:", {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in data.items()})

if __name__ == "__main__":
    main()
