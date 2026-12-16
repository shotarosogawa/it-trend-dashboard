#!/usr/bin/env python3
"""Build site/index.html matching the prototype design:
light-gray bg, white rounded cards, teal accent, hero + 2-layer boxes, KPI x3,
tabbed bar charts, cross table, radar, numbered curation, outlook flow, sources.
Readability: base 16px, notes >=13.5px, darker muted text, sticky TOC nav.
Data is injected from data/data.json + data/manual_market.json + data/picks.json.
LAPRAS values are an index (2024-05 = 100), never a growth percentage:
473 means 4.73x the base month (+373%), and is displayed that way.
"""
import json, os, html, glob, datetime
ROOT = os.path.join(os.path.dirname(__file__), "..")
def load(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f: return json.load(f)
def bars(d, color, suffix=""):
    if not d: return "<p class='note'>データなし</p>"
    mx = max(d.values()) or 1
    out = []
    for k, v in sorted(d.items(), key=lambda x: -x[1]):
        out.append(f'<div class="bar"><span class="bl">{html.escape(str(k))}</span><span class="track"><span class="fill" style="width:{max(3, round(v/mx*100,1))}%;background:{color}"></span></span><span class="bv">{v:,}{suffix}</span></div>')
    return "\n".join(out)
def index_fmt(v):
    """LAPRAS index (base month = 100) as '指数473（4.73倍）'."""
    return "—" if v is None else f"指数{v}（{v/100:.2f}倍）"
def radar_tags(d):
    return {t["tag"] for t in d.get("emerging_tags_new", []) + d.get("emerging_tags_rising", [])}
def previous_snapshot(generated_at):
    """Latest snapshot strictly older than the current data, or None."""
    best = None
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "snapshots", "*.json"))):
        try:
            with open(path, encoding="utf-8") as f: snap = json.load(f)
        except Exception:
            continue
        date = snap.get("generated_at", "")
        if date and date < generated_at and (best is None or date > best.get("generated_at", "")):
            best = snap
    return best
def all_snapshots():
    """All snapshots, oldest first (unparseable files skipped)."""
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "snapshots", "*.json"))):
        try:
            with open(path, encoding="utf-8") as f: out.append(json.load(f))
        except Exception:
            continue
    return sorted(out, key=lambda d: d.get("generated_at", ""))

def history_series(snaps):
    """(dates, rows) for the rolling-28d Qiita counts across snapshots.

    Only snapshots that carry the rolling-28d key are comparable; the older
    month-to-date format is excluded rather than mixed in. Rows are
    (tag, [count per date or None], last - first) sorted by latest count.
    """
    usable = [d for d in snaps if d.get("qiita_counts_rolling_28d")]
    dates = [d["generated_at"] for d in usable]
    tags = set()
    for d in usable: tags.update(d["qiita_counts_rolling_28d"].keys())
    rows = []
    for tag in tags:
        counts = [d["qiita_counts_rolling_28d"].get(tag) for d in usable]
        known = [c for c in counts if c is not None]
        rows.append((tag, counts, (known[-1] - known[0]) if len(known) >= 2 else None))
    rows.sort(key=lambda r: -(r[1][-1] or 0))
    return dates, rows

CHART_COLORS = ["#0f766e", "#1d4ed8", "#b45309", "#6d28d9", "#dc2626", "#0891b2"]

def history_chart(dates, rows, top=5):
    """Inline SVG line chart of the top tags' rolling counts (no JS libs)."""
    series = [(tag, counts) for tag, counts, _ in rows[:top]
              if sum(c is not None for c in counts) >= 2]
    if len(dates) < 2 or not series:
        return '<p class="note">グラフ化できるスナップショットがまだ少ない</p>'
    vals = [c for _, counts in series for c in counts if c is not None]
    lo, hi = min(vals), max(vals)
    pad = max(10, (hi - lo) * 0.15)
    lo, hi = lo - pad, hi + pad
    W, H, L, R, T, B = 860, 250, 56, 14, 14, 30
    def x(i): return L + (W - L - R) * (i / (len(dates) - 1))
    def y(v): return T + (H - T - B) * (1 - (v - lo) / (hi - lo))
    out = [f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" role="img" aria-label="Qiitaタグ別記事数の推移グラフ">']
    for gv in (lo + (hi - lo) * 0.02, (lo + hi) / 2, hi - (hi - lo) * 0.02):
        out.append(f'<line x1="{L}" y1="{y(gv):.1f}" x2="{W - R}" y2="{y(gv):.1f}" stroke="var(--line)"/>'
                   f'<text x="{L - 6}" y="{y(gv) + 4:.1f}" text-anchor="end" font-size="12" fill="var(--mut)">{gv:,.0f}</text>')
    for i, d in enumerate(dates):
        out.append(f'<text x="{x(i):.1f}" y="{H - 8}" text-anchor="middle" font-size="12" fill="var(--mut)">{html.escape(d[5:])}</text>')
    for si, (tag, counts) in enumerate(series):
        color = CHART_COLORS[si % len(CHART_COLORS)]
        pts = " ".join(f"{x(i):.1f},{y(c):.1f}" for i, c in enumerate(counts) if c is not None)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        for i, c in enumerate(counts):
            if c is not None:
                out.append(f'<circle cx="{x(i):.1f}" cy="{y(c):.1f}" r="3.5" fill="{color}"/>')
        last = [c for c in counts if c is not None][-1]
        out.append(f'<text x="{W - R + 2}" y="{y(last) + 4:.1f}" font-size="12" fill="{color}"></text>')
    out.append("</svg>")
    legend = "　".join(
        f'<span style="color:{CHART_COLORS[si % len(CHART_COLORS)]}">●</span> {html.escape(tag)}'
        for si, (tag, _) in enumerate(series))
    return "".join(out) + f'<p class="note">{legend}</p>'

def main():
    data = load("data/data.json"); market = load("data/manual_market.json")
    picks_doc = load("data/picks.json")
    try:
        repo_summaries = load("data/repo_summaries.json").get("summaries", {})
    except Exception:
        repo_summaries = {}
    lap = market["snapshots"][0]
    # Rolling 28-day counts are the current format; fall back to the legacy
    # month-to-date key only for old data files, with a matching label.
    if "qiita_counts_rolling_28d" in data:
        qiita = data["qiita_counts_rolling_28d"]; qiita_label = "直近28日"; qiita_note = "Qiita API、直近28日のタグ別記事数（total-count）"
    else:
        qiita = data.get("qiita_counts_since_month_start", {}); qiita_label = "今月"; qiita_note = "Qiita API、今月1日以降のタグ別記事数（total-count、旧形式）"
    top_q = max(qiita.items(), key=lambda x: x[1]) if qiita else ("-", 0)
    top_fw = max(lap["frameworks"].items(), key=lambda x: x[1])
    # doda KPI comes from the occupation time series (latest month), never
    # from dict ordering or a hard-coded month label.
    doda_occ = market.get("doda_occupation_ratios", {})
    doda_v, doda_month_label = "-", ""
    if doda_occ:
        latest_month = sorted(doda_occ["monthly"].keys())[-1]
        occ_idx = doda_occ["occupations"].index("エンジニア（IT・通信）")
        doda_v = doda_occ["monthly"][latest_month][occ_idx]
        doda_month_label = f"{latest_month[:4]}年{int(latest_month[5:7])}月"
    picks = "".join(f'''<article class="pick"><div class="pick-head"><span class="num">{i+1}</span><h3>{html.escape(p["title"])}</h3><span class="pill">確からしさ: {html.escape(p["confidence"])}</span></div><p><strong>根拠</strong>　{html.escape(p["basis"])}</p><p><strong>見通し</strong>　{html.escape(p["outlook"])}</p></article>''' for i, p in enumerate(picks_doc["picks"]))
    picks_stale = ""
    try:
        age = (datetime.date.fromisoformat(data["generated_at"]) - datetime.date.fromisoformat(picks_doc["updated"])).days
        if age > 28:
            picks_stale = f"最終更新から{age}日経過しているため、根拠の数値が古くなっている可能性がある。"
    except Exception:
        pass
    picks_note = f"キュレーションは手動更新（最終更新 {picks_doc['updated']}）で、週次収集では自動更新されない。{picks_stale}"
    cross_rows = ""
    cross_map = [("Python", qiita.get("Python"), lap["languages"].get("Python")), ("TypeScript", qiita.get("TypeScript"), lap["languages"].get("TypeScript")), ("Java", qiita.get("Java"), lap["languages"].get("Java")), ("C#", qiita.get("C#"), lap["languages"].get("C#")), ("Go", qiita.get("Go"), lap["languages"].get("Go")), ("Rust", qiita.get("Rust"), lap["languages"].get("Rust")), ("Flutter", qiita.get("Flutter"), lap["languages"].get("Dart"))]
    for name, interest, demand in cross_map:
        interest_txt = f"{interest:,}件" if interest is not None else "—"
        cross_rows += f'<tr><th>{html.escape(name)}</th><td>{interest_txt}</td><td>{index_fmt(demand)}</td></tr>'
    # --- 求人需要の下落（doda職種別、前年同月比） ---
    decline_rows = ""; decline_note = ""
    if doda_occ:
        months = sorted(doda_occ["monthly"].keys())
        latest = months[-1]
        ly, lm = int(latest[:4]), int(latest[5:7])
        prev_key = f"{ly-1:04d}-{lm:02d}"
        entries = []
        for i, occ in enumerate(doda_occ["occupations"]):
            cur = doda_occ["monthly"][latest][i]
            prev = doda_occ["monthly"].get(prev_key, [None]*len(doda_occ["occupations"]))[i]
            ratio = (cur/prev*100) if prev else None
            entries.append((occ, cur, prev, ratio))
        entries.sort(key=lambda x: (x[3] is None, x[3]))
        for occ, cur, prev, ratio in entries:
            if ratio is None:
                judge, rtxt = "—", "—"
            elif ratio < 95:
                judge, rtxt = "下落", f"{ratio:.0f}%"
            elif ratio <= 105:
                judge, rtxt = "横ばい", f"{ratio:.0f}%"
            else:
                judge, rtxt = "上昇", f"{ratio:.0f}%"
            style = ' style="color:#b91c1c;font-weight:700"' if judge == "下落" else ""
            decline_rows += f'<tr><th>{html.escape(occ)}</th><td>{cur:.2f}倍</td><td>{(f"{prev:.2f}倍") if prev else "—"}</td><td{style}>{rtxt}</td><td{style}>{judge}</td></tr>'
        decline_note = f'出典: {html.escape(doda_occ["source"])}（取得 {doda_occ["retrieved"]}）。{html.escape(doda_occ["definition"])} 最新月 {ly}年{lm}月と前年同月の比較。下落は前年同月比95%未満、横ばいは95〜105%、上昇は105%超として機械的に判定した参考表示であり、需要水準そのもの（倍率の高低）とは別に読む。なお求人倍率は求人数÷転職希望者数なので、下落は求人の減少だけでなく転職希望者の増加でも起こる。'
    # Only verified repos are shown, and never as direct links: new high-star
    # repos include star-farmed / tool-disguised distribution repos.
    verified_repos = [r for r in data.get("github_new_hot_repos", []) if r.get("verified")]
    def repo_overview(r):
        cats = "".join(f'<span class="pill">{html.escape(c)}</span> ' for c in r.get("categories", []))
        langs = "、".join(f'{html.escape(l["name"])} {l["pct"]}%' for l in r.get("languages", []))
        tech = langs or html.escape(r.get("language") or "-")
        topics = "、".join(html.escape(t) for t in r.get("topics", []))
        summary = repo_summaries.get(r["name"]) or (
            f'{"・".join(r.get("categories", ["その他"]))}系のプロジェクト。主な技術は{tech}。'
            "日本語要約は未登録のため、カテゴリと技術構成から表示している。")
        lines = [f'<strong>{html.escape(r["name"])}</strong> <span class="pill amber">★{r["stars"]:,}</span> {cats}',
                 f'<span class="note">概要: {html.escape(summary)}</span>',
                 f'<span class="note">技術構成: {tech} / 作成 {r["created"]} / フォーク {r["forks"]:,}'
                 + (f' / ライセンス {html.escape(r["license"])}' if r.get("license") else "") + "</span>"]
        if topics:
            lines.append(f'<span class="note">トピック: {topics}</span>')
        return "<br>".join(lines)
    # One repo at a time: tab row + prev/next, so the overview column does
    # not make the page vertically long.
    shown_repos = verified_repos[:12]
    if shown_repos:
        def tab_label(name):
            short = name.split("/")[-1]
            return short if len(short) <= 24 else short[:23] + "…"
        repo_tabs = "".join(
            f'<button class="repo-tab{" active" if i == 0 else ""}" data-i="{i}" type="button" title="{html.escape(r["name"])}">'
            f'{html.escape(tab_label(r["name"]))}</button>'
            for i, r in enumerate(shown_repos))
        repo_panels = "".join(
            f'<div class="repo-panel{" active" if i == 0 else ""}" data-i="{i}">{repo_overview(r)}</div>'
            for i, r in enumerate(shown_repos))
        repos = (f'<div class="repo-tabs">{repo_tabs}</div>{repo_panels}'
                 f'<div class="repo-nav"><button class="repo-prev" type="button">← 前へ</button>'
                 f'<span class="note repo-count">1 / {len(shown_repos)}</span>'
                 f'<button class="repo-next" type="button">次へ →</button></div>')
    else:
        repos = '<p class="note">検証条件を通過したリポジトリなし（次回収集で再判定）</p>'
    # Snapshot continuity: compare this radar with the previous snapshot.
    prev_snap = previous_snapshot(data["generated_at"])
    prev_radar = radar_tags(prev_snap) if prev_snap else set()
    def continuity(tag):
        if not prev_snap: return ""
        return f'・前回（{prev_snap["generated_at"]}）から継続' if tag in prev_radar else '・今回新たに出現'
    def authors_txt(t):
        return f'・{t["authors"]}人' if t.get("authors") is not None else ""
    new_tags = "".join(f'<li><strong>{html.escape(t["tag"])}</strong><br><span class="note">直近14日サンプル {t["recent"]}件{authors_txt(t)}・前の14日に出現なし{continuity(t["tag"])}</span></li>' for t in data.get("emerging_tags_new", []))
    rising = "".join(f'<li><strong>{html.escape(t["tag"])}</strong><br><span class="note">前の14日 {t["prev"]}件→直近14日 {t["recent"]}件（{t["ratio"]}倍）{authors_txt(t)}{continuity(t["tag"])}</span></li>' for t in data.get("emerging_tags_rising", []))
    disappeared = sorted(prev_radar - radar_tags(data)) if prev_snap else []
    disappeared_txt = ("、".join(html.escape(t) for t in disappeared)
                       if disappeared else "なし")
    radar_lead = ("新しく出てきたもの・急に注目が集まったものの「候補」。直近14日とその前の14日を、日ごとに均等にサンプリングして比べている。著者3人未満のタグと季節タグ（AdventCalendar等）は除外した。"
                  + (f"前回スナップショット（{prev_snap['generated_at']}）との比較で「継続／今回新たに出現」を付け、前回あって今回消えたタグは下に示す。" if prev_snap else "比較できる前回スナップショットがまだないため、出現と断定せず要観測として扱う。")
                  + ("前回分は旧方式（サンプリングとしきい値が異なる）で収集されているため、消えたタグには方式変更の影響も含まれる。" if prev_snap and not prev_snap.get("qiita_window", {}).get("recent_stats") else ""))
    window = data.get("qiita_window", {})
    sampling_note = ""
    if window.get("recent_stats"):
        rs, ps = window["recent_stats"], window["prev_stats"]
        sampling_note = (f"サンプリング実績: 直近14日 {rs['days_succeeded']}/{rs['days_requested']}日・{rs['items_sampled']}件、"
                         f"前の14日 {ps['days_succeeded']}/{ps['days_requested']}日・{ps['items_sampled']}件（各日最新100件まで）。")
    hist_dates, hist_rows = history_series(all_snapshots())
    hist_head = "".join(f"<th>{html.escape(d[5:])}</th>" for d in hist_dates)
    def delta_fmt(v):
        if v is None: return "—"
        return f"+{v:,}" if v > 0 else f"{v:,}"
    hist_body = "".join(
        "<tr><td>" + html.escape(tag) + "</td>" +
        "".join(f"<td>{c:,}</td>" if c is not None else "<td>—</td>" for c in counts) +
        f"<td>{delta_fmt(delta)}</td></tr>"
        for tag, counts, delta in hist_rows)
    rising_hist = ""
    rising_counter = {}
    for snap in all_snapshots():
        tags_r = [t["tag"] for t in snap.get("emerging_tags_rising", [])]
        for t in tags_r: rising_counter[t] = rising_counter.get(t, 0) + 1
        rising_hist += (f'<li><strong>{html.escape(snap.get("generated_at", "?"))}</strong><br>'
                        f'<span class="note">{"、".join(html.escape(t) for t in tags_r) or "なし"}</span></li>')
    persistent = "、".join(html.escape(f"{t}（{c}回）") for t, c in
                           sorted(rising_counter.items(), key=lambda x: -x[1]) if c >= 2) or "なし"
    page = f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>IT技術トレンド・ダッシュボード</title><style>
:root{{--ink:#16233a;--mut:#475569;--line:#dde4ee;--bg:#eef2f6;--card:#fff;--teal:#0f766e;--teal2:#14b8a6;--amber:#b45309;--violet:#6d28d9;--blue:#1d4ed8}}
*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}
body{{font-family:"Hiragino Kaku Gothic ProN","Yu Gothic",system-ui,sans-serif;margin:0;background:var(--bg);color:var(--ink);font-size:16px;line-height:1.8}}
.wrap{{max-width:920px;margin:0 auto;padding:0 18px}}
.hero{{padding:34px 0 8px}}.hero h1{{font-size:1.85rem;margin:0 0 8px;line-height:1.4}}.hero h1 .accent{{color:var(--teal)}}
.hero .lead{{color:var(--mut);margin:0;font-size:1rem}}
.layers{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin:18px 0 4px}}
.layer{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 18px}}.layer b{{color:var(--teal)}}
nav.toc{{position:sticky;top:0;background:rgba(238,242,246,.94);backdrop-filter:blur(4px);padding:10px 0;z-index:5;border-bottom:1px solid var(--line)}}
nav.toc a{{color:var(--ink);text-decoration:none;font-size:.92rem;margin-right:16px;font-weight:600}}nav.toc a:hover{{color:var(--teal)}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:20px 0}}
.kpi{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px}}.kpi .kv{{font-size:1.9rem;font-weight:800;color:var(--teal);line-height:1.3}}
.kpi .kl{{color:var(--mut);font-size:.92rem}}
section{{margin:30px 0}}h2{{font-size:1.25rem;margin:0 0 6px}}h2 .no{{color:var(--teal);margin-right:8px}}
.sec-lead{{color:var(--mut);margin:0 0 14px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px 22px}}
.tabs{{display:flex;gap:8px;margin-bottom:14px;flex-wrap:wrap}}
.tab{{border:1px solid var(--line);background:#fff;border-radius:999px;padding:7px 16px;font-size:.95rem;cursor:pointer;font-weight:600}}
.tab.active{{background:var(--teal);color:#fff;border-color:var(--teal)}}.panel{{display:none}}.panel.active{{display:block}}
.repo-tabs{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}}
.repo-tab{{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:6px 14px;font-size:.9rem;cursor:pointer;font-weight:600;white-space:nowrap;max-width:210px;overflow:hidden;text-overflow:ellipsis}}
.repo-tab.active{{background:var(--teal);color:#fff;border-color:var(--teal)}}
.repo-panel{{display:none;line-height:1.9}}.repo-panel.active{{display:block}}
.repo-nav{{display:flex;justify-content:space-between;align-items:center;margin-top:14px}}
.repo-nav button{{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:6px 16px;font-size:.92rem;cursor:pointer;font-weight:600}}
.bar{{display:flex;align-items:center;gap:10px;margin:8px 0}}.bl{{width:108px;text-align:right;font-size:.95rem}}
.track{{flex:1;background:#e8edf3;border-radius:999px;height:17px;overflow:hidden}}.fill{{display:block;height:100%;border-radius:999px}}
.bv{{font-size:.95rem;min-width:64px;font-variant-numeric:tabular-nums}}
table.cross{{width:100%;border-collapse:collapse}}table.cross th,table.cross td{{border-bottom:1px solid var(--line);padding:9px 8px;text-align:left}}
table.cross thead th{{color:var(--mut);font-size:.92rem}}
ul.radar{{list-style:none;padding:0;margin:0}}ul.radar li{{padding:10px 0;border-bottom:1px dashed var(--line)}}ul.radar li:last-child{{border-bottom:none}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px}}
.pill{{display:inline-block;background:#ccfbf1;color:#115e59;border-radius:999px;padding:2px 11px;font-size:.85rem;font-weight:700}}
.pill.amber{{background:#fef3c7;color:#92400e}}
.pick{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 22px;margin:12px 0}}
.pick-head{{display:flex;align-items:center;gap:10px;flex-wrap:wrap}}.pick-head h3{{margin:0;font-size:1.08rem}}
.num{{background:var(--teal);color:#fff;width:28px;height:28px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-weight:800;flex:none}}
.pick p{{margin:8px 0 0}}
.flow{{display:flex;gap:8px;flex-wrap:wrap;align-items:center}}.step{{background:#f0fdfa;border:1px solid #99f6e4;border-radius:12px;padding:10px 14px;font-weight:700}}
.arrow{{color:var(--mut)}}
.note{{color:var(--mut);font-size:.88rem}}
footer{{border-top:1px solid var(--line);margin-top:36px;padding:20px 0 34px}}footer p{{color:var(--mut);font-size:.9rem;margin:6px 0}}
a{{color:var(--blue)}}

html[data-theme="dark"]{{--ink:#e6edf6;--mut:#a9bcd4;--line:#2b3a4f;--bg:#0b1220;--card:#121e30;--teal:#2dd4bf;--teal2:#2dd4bf}}
html[data-theme="dark"] .track{{background:#1e293b}}
html[data-theme="dark"] .tab{{background:#121e30;color:var(--ink)}}
html[data-theme="dark"] .tab.active{{background:var(--teal);color:#04211d}}
html[data-theme="dark"] nav.toc{{background:rgba(11,18,32,.94)}}
html[data-theme="dark"] .step{{background:#0b2e2a;border-color:#115e59}}
html[data-theme="dark"] .pill{{background:#083f3a;color:#5eead4}}
html[data-theme="dark"] .pill.amber{{background:#45300a;color:#fcd34d}}
html.js .page-section{{display:none}}html.js .page-section.active{{display:block}}
nav.toc .wrap{{display:flex;flex-wrap:wrap;gap:6px;align-items:center}}
nav.toc a{{white-space:nowrap;border-radius:999px;padding:4px 12px;margin-right:0}}
nav.toc a.active{{background:var(--teal);color:#fff}}
.theme-btn{{float:right;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:6px 14px;font-size:.9rem;cursor:pointer;font-weight:600}}
</style></head><body>
<div class="wrap"><div class="hero"><h1>IT技術トレンド・<span class="accent">ダッシュボード</span></h1>
<p class="lead">日本のITエンジニア市場を、無料の公開データだけで週次観測する。生成日: {data['generated_at']}</p>
<div class="layers"><div class="layer"><b>データ層</b>　Qiita・GitHub・求人公開集計の客観データを、そのままグラフと表で示す。</div>
<div class="layer"><b>キュレーション層</b>　ごまが「今見るべき技術」を選び、根拠と見通しと確からしさを付ける。選外のデータもデータ層で辿れる。</div></div></div></div>
<nav class="toc"><div class="wrap"><a class="sec-link active" data-s="data" href="#data">データ層</a><a class="sec-link" data-s="decline" href="#decline">求人需要の下落</a><a class="sec-link" data-s="radar" href="#radar">新規出現レーダー</a><a class="sec-link" data-s="history" href="#history">変遷</a><a class="sec-link" data-s="picks" href="#picks">今見るべき3つ</a><a class="sec-link" data-s="outlook" href="#outlook">見通し</a><a class="sec-link" data-s="sources" href="#sources">出典・限界</a><button class="theme-btn" id="themeBtn" type="button">🌙 ダーク</button></div></nav>
<main class="wrap">
<section id="data" class="page-section active">
<div class="kpis">
<div class="kpi"><span class="kv">{top_q[1]:,}件</span><span class="kl">Qiita {qiita_label}最多タグ「{html.escape(str(top_q[0]))}」の記事数（関心）</span></div>
<div class="kpi"><span class="kv">{top_fw[1]/100:.2f}倍</span><span class="kl">求人数の指数が最大のフレームワーク「{html.escape(top_fw[0])}」指数{top_fw[1]}（LAPRAS、2024年5月=100→2026年5月）</span></div>
<div class="kpi"><span class="kv">{doda_v}倍</span><span class="kl">エンジニア（IT・通信）の転職求人倍率（doda、{doda_month_label}）</span></div></div>
<h2><span class="no">01</span>データ層</h2><p class="sec-lead">指標ごとに「何を数えているか」を分けて読む。記事数＝関心、求人数の指数＝雇用側の表明であり、どちらも実務利用数そのものではない。</p>
<div class="card"><div class="tabs">
<button class="tab active" data-t="p1">国内の関心（Qiita）</button><button class="tab" data-t="p2">求人数の指数・言語</button><button class="tab" data-t="p3">求人数の指数・FW</button></div>
<div class="panel active" id="p1">{bars(qiita, '#0f766e')}<p class="note">出典: {qiita_note}。取得日 {data['generated_at']}。「AI」と「生成AI」のように重なるタグは同じ記事が両方に数えられるため、合計や単純な大小比較はできない。</p></div>
<div class="panel" id="p2">{bars(lap['languages'], '#1d4ed8')}<p class="note">出典: {html.escape(lap['source'])}。値は2024年5月を100とした指数であり、伸び率（%）ではない。指数248は2.48倍（+148%）を意味する。絶対件数でもない。</p></div>
<div class="panel" id="p3">{bars(lap['frameworks'], '#6d28d9')}<p class="note">値は2024年5月を100とした指数。指数473は4.73倍（+373%）を意味する。</p></div></div>
<div class="card" style="margin-top:12px"><h3 style="margin-top:0">関心 × 需要の横断表</h3>
<table class="cross"><thead><tr><th>技術</th><th>Qiita記事数（{qiita_label}）</th><th>求人数の指数（LAPRAS、2024年5月=100）</th></tr></thead><tbody>{cross_rows}</tbody></table>
<p class="note">母集団も時期も異なる指標の併記であり、単純な換算はできない。方向が一致するかを見るための表。</p></div></section>
<section id="decline" class="page-section"><h2><span class="no">02</span>求人需要の下落（落ち目集計）</h2><p class="sec-lead">伸びている技術だけでなく、需要が減っている職種も別で集計する。スキル単位の求人数の指数（LAPRAS）は対象12言語・11フレームワークの全項目が指数100超で、減ったスキルはこの材料からは拾えないため、職種レベルの求人倍率の前年同月比を主材料にする。</p>
<div class="card"><h3 style="margin-top:0">職種別 転職求人倍率と前年同月比（下落順）</h3>
<table class="cross"><thead><tr><th>職種</th><th>最新月</th><th>前年同月</th><th>前年同月比</th><th>判定</th></tr></thead><tbody>{decline_rows or '<tr><td>データなし</td></tr>'}</tbody></table>
<p class="note">{decline_note}</p>
<p class="note">スキルレベルの補助シグナル（Qiita記事数・GitHub活動量の冷え込み）はスナップショット蓄積中であり、判定できる蓄積量になるまで表示しない。求人需要そのものとは言い切れない指標のため、別枠で扱う。</p></div></section>
<section id="radar" class="page-section"><h2><span class="no">03</span>新規出現レーダー</h2><p class="sec-lead">{radar_lead}</p><p class="note">{sampling_note}</p>
<div class="grid2"><div class="card"><h3 style="margin-top:0">新たに目立ち始めたタグ</h3><ul class="radar">{new_tags or '<li>該当なし</li>'}</ul></div>
<div class="card"><h3 style="margin-top:0">急上昇タグ</h3><ul class="radar">{rising or '<li>該当なし</li>'}</ul></div></div>
<div class="card" style="margin-top:12px"><h3 style="margin-top:0">前回あって今回消えたタグ</h3><p class="note">{disappeared_txt}</p></div>
<div class="card" style="margin-top:12px"><h3 style="margin-top:0">GitHub・新規公開＆高スター（直近30日、検証条件通過分のみ）</h3>{repos}
<p class="note">スターは注目の指標であり採用実績ではない。新規高スターにはスター操作や、ツールを装った配布リポジトリが混ざるため、フォーク／スター比・説明文の有無・オーナーのアカウント年齢（180日以上）・コントリビューター2人以上を通過したものだけを、直接リンクなしで名前だけ表示する。気になるものは名前で検索し、内容を確認してから触ること。概要は説明文・トピックをもとにした日本語要約で、内容は各リポジトリの自己申告。カテゴリはキーワードによる機械判定の読み補助で、実在や性能を検証したものではない。</p></div></section>
<section id="history" class="page-section"><h2><span class="no">04</span>変遷</h2><p class="sec-lead">スナップショットが貯まってきたので、数値の移り変わりも見られるようにした。Qiita件数は直近28日のローリング集計同士だけを比べている（旧形式の月初起点集計は混ぜていない）。28日窓同士は重なりが大きいため、数日の増減は誤差の範囲であり、週単位で数ポイント続く動きを変化と読む。</p>
<div class="card"><h3 style="margin-top:0">Qiitaタグ別記事数（直近28日）の推移</h3>{history_chart(hist_dates, hist_rows)}
<table class="cross"><thead><tr><th>タグ</th>{hist_head}<th>初回→最新</th></tr></thead><tbody>{hist_body or '<tr><td>データなし</td></tr>'}</tbody></table>
<p class="note">出典: Qiita API、各スナップショット時点の直近28日集計。タグ同士は重なる記事を含むため、合計や順位の入れ替わりだけで断定しない。</p></div>
<div class="card" style="margin-top:12px"><h3 style="margin-top:0">急上昇タグの履歴</h3><ul class="radar">{rising_hist or '<li>データなし</li>'}</ul>
<p class="note">複数回登場したタグ: {persistent}。一度だけの登場は一時的な話題の可能性が高い。</p></div></section>
<section id="picks" class="page-section"><h2><span class="no">05</span>今見るべき3つ（キュレーション層）</h2><p class="sec-lead">ごまの選定。選定理由はデータ層とレーダーに紐づけている。{picks_note}</p>{picks}</section>
<section id="outlook" class="page-section"><h2><span class="no">06</span>見通し</h2><div class="card">
<div class="flow"><span class="step">話題化（記事）</span><span class="arrow">→</span><span class="step">利用（DL・依存）</span><span class="arrow">→</span><span class="step">開発の定着</span><span class="arrow">→</span><span class="step">求人化</span></div>
<p>技術はこの順に遅れて現れることが多い。いま記事だけが伸びている技術は「先行指標」、求人にまで到達した技術は「実需化」と読む。単一指標で将来を断定せず、段階の進み具合で見通しを立てる。</p></div></section>
</main>
<footer id="sources" class="page-section"><div class="wrap">
<p><strong>出典・限界</strong></p>
<p>Qiita API（タグ別記事数、{data['generated_at']}取得）／ GitHub Search API（新規リポジトリ、検証条件通過分のみ表示）／ LAPRAS求人需要動向（{html.escape(lap['source'])}、取得 {lap['retrieved']}、手動スナップショット）／ doda転職求人倍率レポート（最新月 {doda_month_label}、取得 {doda_occ.get('retrieved','-')}）。</p>
<p>本ページは動向把握を目的とし、厳密な市場推計ではない。各指標の母集団は媒体ごとに異なり、水準の単純比較はできない。求人データは公開集計のみを用い、自動収集は行っていない。</p>
</div></footer>
<script>
document.documentElement.classList.add('js');
(function(){{var links=document.querySelectorAll('.sec-link'),secs=document.querySelectorAll('.page-section');
function show(id){{var found=false;
secs.forEach(function(x){{var on=x.id===id;if(on)found=true;x.classList.toggle('active',on)}});
if(!found){{show('data');return;}}
links.forEach(function(a){{a.classList.toggle('active',a.dataset.s===id)}});}}
links.forEach(function(a){{a.addEventListener('click',function(e){{e.preventDefault();history.replaceState(null,'','#'+a.dataset.s);show(a.dataset.s);window.scrollTo({{top:0}});}})}});
window.addEventListener('hashchange',function(){{show(location.hash.slice(1)||'data')}});
show(location.hash.slice(1)||'data');}})();
document.querySelectorAll('.tab').forEach(function(b){{b.addEventListener('click',function(){{
document.querySelectorAll('.tab').forEach(function(x){{x.classList.remove('active')}});
document.querySelectorAll('.panel').forEach(function(x){{x.classList.remove('active')}});
b.classList.add('active');document.getElementById(b.dataset.t).classList.add('active');}});}});
(function(){{var tabs=document.querySelectorAll('.repo-tab'),panels=document.querySelectorAll('.repo-panel'),count=document.querySelector('.repo-count'),cur=0;
if(!tabs.length)return;
function show(i){{cur=(i+tabs.length)%tabs.length;
tabs.forEach(function(x,j){{x.classList.toggle('active',j===cur)}});
panels.forEach(function(x,j){{x.classList.toggle('active',j===cur)}});
if(count)count.textContent=(cur+1)+' / '+tabs.length;}}
tabs.forEach(function(b,i){{b.addEventListener('click',function(){{show(i)}})}});
var prev=document.querySelector('.repo-prev'),next=document.querySelector('.repo-next');
if(prev)prev.addEventListener('click',function(){{show(cur-1)}});
if(next)next.addEventListener('click',function(){{show(cur+1)}});}})();
</script></body></html>"""
    theme_js = "<script>(function(){var r=document.documentElement;var s=null;try{s=localStorage.getItem('theme')}catch(e){}var d=s?s==='dark':window.matchMedia('(prefers-color-scheme: dark)').matches;function a(){r.dataset.theme=d?'dark':'light';document.getElementById('themeBtn').textContent=d?'ライトモード':'ダークモード';}document.getElementById('themeBtn').addEventListener('click',function(){d=!d;try{localStorage.setItem('theme',d?'dark':'light')}catch(e){}a();});a();})();</script>"
    page = page.replace("</body></html>", theme_js + "</body></html>")
    os.makedirs(os.path.join(ROOT, "site"), exist_ok=True)
    with open(os.path.join(ROOT, "site", "index.html"), "w", encoding="utf-8") as f: f.write(page)
    print("built", len(page))
if __name__ == "__main__": main()
