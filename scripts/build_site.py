#!/usr/bin/env python3
"""Build site/index.html matching the prototype design:
light-gray bg, white rounded cards, teal accent, hero + 2-layer boxes, KPI x3,
tabbed bar charts, cross table, radar, numbered curation, outlook flow, sources.
Readability: base 16px, notes >=13.5px, darker muted text, sticky TOC nav.
Data is injected from data/data.json + data/manual_market.json only.
"""
import json, os, html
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
PICKS = [
 ("Python × FastAPI × 生成AI/RAG", "高", "Qiitaで生成AI・Pythonの記事が厚く、求人伸びはPython +248%・FastAPI +473%（LAPRAS）。関心と求人が同じ方向を向いている。", "RAG／AIエージェント実装の需要は当面拡大。次は評価設計までできる人が差別化点になる。"),
 ("Java × Spring Boot × クラウド", "高", "Java +224%・Spring Boot +410%（LAPRAS）。基幹系の更新とクラウド移行という実需が土台にある伸び。", "急騰型ではないが底堅い。AWSとIaCを足した人材の単価帯が上がりやすい。"),
 ("Flutter / Dart", "中", "Dart +269%（LAPRAS）。モバイルは供給が少なく、Kotlin/Swiftもスキル需要指数の上位にいる。", "クロスプラットフォーム化の追い風。供給が増える前に先行できれば優位が作れる。"),
]
def main():
    data = load("data/data.json"); market = load("data/manual_market.json")
    lap = market["snapshots"][0]; doda = market["snapshots"][1]["values"]
    qiita = data.get("qiita_counts_since_month_start", {})
    top_q = max(qiita.items(), key=lambda x: x[1]) if qiita else ("-", 0)
    top_fw = max(lap["frameworks"].items(), key=lambda x: x[1])
    doda_v = list(doda.values())[0]
    picks = "".join(f'''<article class="pick"><div class="pick-head"><span class="num">{i+1}</span><h3>{html.escape(t)}</h3><span class="pill">確からしさ: {c}</span></div><p><strong>根拠</strong>　{html.escape(b)}</p><p><strong>見通し</strong>　{html.escape(o)}</p></article>''' for i, (t, c, b, o) in enumerate(PICKS))
    cross_rows = ""
    cross_map = [("Python", qiita.get("Python"), lap["languages"].get("Python")), ("TypeScript", qiita.get("TypeScript"), lap["languages"].get("TypeScript")), ("Java", qiita.get("Java"), lap["languages"].get("Java")), ("C#", qiita.get("C#"), lap["languages"].get("C#")), ("Go", qiita.get("Go"), None), ("Rust", qiita.get("Rust"), None), ("Flutter", qiita.get("Flutter"), lap["languages"].get("Dart"))]
    for name, interest, demand in cross_map:
        cross_rows += f'<tr><th>{html.escape(name)}</th><td>{interest:,}件</td><td>{("+" + str(demand) + "%") if demand else "—"}</td></tr>' if interest is not None else ""
    # --- 求人需要の下落（doda職種別、前年同月比） ---
    doda_occ = market.get("doda_occupation_ratios", {})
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
        decline_note = f'出典: {html.escape(doda_occ["source"])}（取得 {doda_occ["retrieved"]}）。{html.escape(doda_occ["definition"])} 最新月 {ly}年{lm}月と前年同月の比較。下落は前年同月比95%未満、横ばいは95〜105%、上昇は105%超として機械的に判定した参考表示であり、需要水準そのもの（倍率の高低）とは別に読む。'
    repos = "".join(f'<li><a href="{html.escape(r["url"])}">{html.escape(r["name"])}</a> <span class="pill amber">★{r["stars"]:,}</span><br><span class="note">{html.escape(r["language"] or "-")} / {r["created"]} — {html.escape(r["description"])}</span></li>' for r in data.get("github_new_hot_repos", [])[:8])
    new_tags = "".join(f'<li><strong>{html.escape(t["tag"])}</strong><br><span class="note">直近サンプル {t["recent"]}件・前期間に出現なし</span></li>' for t in data.get("emerging_tags_new", []))
    rising = "".join(f'<li><strong>{html.escape(t["tag"])}</strong><br><span class="note">{t["prev"]}→{t["recent"]}件（{t["ratio"]}倍）</span></li>' for t in data.get("emerging_tags_rising", []))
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
.theme-btn{{float:right;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:6px 14px;font-size:.9rem;cursor:pointer;font-weight:600}}
</style></head><body>
<div class="wrap"><div class="hero"><h1>IT技術トレンド・<span class="accent">ダッシュボード</span></h1>
<p class="lead">日本のITエンジニア市場を、無料の公開データだけで週次観測する。生成日: {data['generated_at']}</p>
<div class="layers"><div class="layer"><b>データ層</b>　Qiita・GitHub・求人公開集計の客観データを、そのままグラフと表で示す。</div>
<div class="layer"><b>キュレーション層</b>　ごまが「今見るべき技術」を選び、根拠と見通しと確からしさを付ける。選外のデータもデータ層で辿れる。</div></div></div></div>
<nav class="toc"><div class="wrap"><a href="#data">データ層</a><a href="#decline">求人需要の下落</a><a href="#radar">新規出現レーダー</a><a href="#picks">今見るべき3つ</a><a href="#outlook">見通し</a><a href="#sources">出典・限界</a><button class="theme-btn" id="themeBtn" type="button">🌙 ダーク</button></div></nav>
<main class="wrap">
<div class="kpis">
<div class="kpi"><span class="kv">{top_q[1]:,}件</span><span class="kl">Qiita 今月最多タグ「{html.escape(str(top_q[0]))}」の記事数（関心）</span></div>
<div class="kpi"><span class="kv">+{top_fw[1]}%</span><span class="kl">求人伸び最大のフレームワーク「{html.escape(top_fw[0])}」（LAPRAS、2024年5月→2026年5月）</span></div>
<div class="kpi"><span class="kv">{doda_v}倍</span><span class="kl">エンジニア（IT・通信）の転職求人倍率（doda、2026年10月）</span></div></div>
<section id="data"><h2><span class="no">01</span>データ層</h2><p class="sec-lead">指標ごとに「何を数えているか」を分けて読む。記事数＝関心、求人伸び＝雇用側の表明であり、どちらも実務利用数そのものではない。</p>
<div class="card"><div class="tabs">
<button class="tab active" data-t="p1">国内の関心（Qiita）</button><button class="tab" data-t="p2">求人需要の伸び・言語</button><button class="tab" data-t="p3">求人需要の伸び・FW</button></div>
<div class="panel active" id="p1">{bars(qiita, '#0f766e')}<p class="note">出典: Qiita API、今月1日以降のタグ別記事数（total-count）。取得日 {data['generated_at']}。</p></div>
<div class="panel" id="p2">{bars(lap['languages'], '#1d4ed8', '%')}<p class="note">出典: {html.escape(lap['source'])}。伸び率は相対比であり絶対件数ではない。</p></div>
<div class="panel" id="p3">{bars(lap['frameworks'], '#6d28d9', '%')}</div></div>
<div class="card" style="margin-top:12px"><h3 style="margin-top:0">関心 × 需要の横断表</h3>
<table class="cross"><thead><tr><th>技術</th><th>Qiita記事数（今月）</th><th>求人伸び（LAPRAS）</th></tr></thead><tbody>{cross_rows}</tbody></table>
<p class="note">母集団も時期も異なる指標の併記であり、単純な換算はできない。方向が一致するかを見るための表。</p></div></section>
<section id="decline"><h2><span class="no">02</span>求人需要の下落（落ち目集計）</h2><p class="sec-lead">伸びている技術だけでなく、需要が減っている職種も別で集計する。スキル単位の求人伸び（LAPRAS）は対象12言語・11フレームワークの全項目が100%超で、減ったスキルはこの材料からは拾えないため、職種レベルの求人倍率の前年同月比を主材料にする。</p>
<div class="card"><h3 style="margin-top:0">職種別 転職求人倍率と前年同月比（下落順）</h3>
<table class="cross"><thead><tr><th>職種</th><th>最新月</th><th>前年同月</th><th>前年同月比</th><th>判定</th></tr></thead><tbody>{decline_rows or '<tr><td>データなし</td></tr>'}</tbody></table>
<p class="note">{decline_note}</p>
<p class="note">スキルレベルの補助シグナル（Qiita記事数・GitHub活動量の冷え込み）はスナップショット蓄積中であり、判定できる蓄積量になるまで表示しない。求人需要そのものとは言い切れない指標のため、別枠で扱う。</p></div></section>
<section id="radar"><h2><span class="no">03</span>新規出現レーダー</h2><p class="sec-lead">新しく出てきたもの・急に注目が集まったものの「候補」。初回スナップショットでは前回比較が限られるため、出現と断定せず要観測として扱う。</p>
<div class="grid2"><div class="card"><h3 style="margin-top:0">新たに目立ち始めたタグ</h3><ul class="radar">{new_tags or '<li>該当なし</li>'}</ul></div>
<div class="card"><h3 style="margin-top:0">急上昇タグ</h3><ul class="radar">{rising or '<li>該当なし</li>'}</ul></div></div>
<div class="card" style="margin-top:12px"><h3 style="margin-top:0">GitHub・新規公開＆高スター（直近30日）</h3><ul class="radar">{repos or '<li>該当なし</li>'}</ul>
<p class="note">スターは注目の指標であり採用実績ではない。新規高スターにはスター操作が疑われるものも混ざるため、裏付けが取れるまでは候補止まりとする。</p></div></section>
<section id="picks"><h2><span class="no">04</span>今見るべき3つ（キュレーション層）</h2><p class="sec-lead">ごまの選定。選定理由はデータ層とレーダーに紐づけている。</p>{picks}</section>
<section id="outlook"><h2><span class="no">05</span>見通し</h2><div class="card">
<div class="flow"><span class="step">話題化（記事）</span><span class="arrow">→</span><span class="step">利用（DL・依存）</span><span class="arrow">→</span><span class="step">開発の定着</span><span class="arrow">→</span><span class="step">求人化</span></div>
<p>技術はこの順に遅れて現れることが多い。いま記事だけが伸びている技術は「先行指標」、求人にまで到達した技術は「実需化」と読む。単一指標で将来を断定せず、段階の進み具合で見通しを立てる。</p></div></section>
</main>
<footer id="sources"><div class="wrap">
<p><strong>出典・限界</strong></p>
<p>Qiita API（タグ別記事数、{data['generated_at']}取得）／ GitHub Search API（新規リポジトリ）／ LAPRAS求人需要動向（{html.escape(lap['source'])}、取得 {lap['retrieved']}、手動スナップショット）／ doda転職求人倍率レポート（2026年10月、取得 {lap['retrieved']}）。</p>
<p>本ページは動向把握を目的とし、厳密な市場推計ではない。各指標の母集団は媒体ごとに異なり、水準の単純比較はできない。求人データは公開集計のみを用い、自動収集は行っていない。</p>
</div></footer>
<script>
document.querySelectorAll('.tab').forEach(function(b){{b.addEventListener('click',function(){{
document.querySelectorAll('.tab').forEach(function(x){{x.classList.remove('active')}});
document.querySelectorAll('.panel').forEach(function(x){{x.classList.remove('active')}});
b.classList.add('active');document.getElementById(b.dataset.t).classList.add('active');}});}});

</script></body></html>"""
    theme_js = "<script>(function(){var r=document.documentElement;var s=null;try{s=localStorage.getItem('theme')}catch(e){}var d=s?s==='dark':window.matchMedia('(prefers-color-scheme: dark)').matches;function a(){r.dataset.theme=d?'dark':'light';document.getElementById('themeBtn').textContent=d?'ライトモード':'ダークモード';}document.getElementById('themeBtn').addEventListener('click',function(){d=!d;try{localStorage.setItem('theme',d?'dark':'light')}catch(e){}a();});a();})();</script>"
    page = page.replace("</body></html>", theme_js + "</body></html>")
    os.makedirs(os.path.join(ROOT, "site"), exist_ok=True)
    with open(os.path.join(ROOT, "site", "index.html"), "w", encoding="utf-8") as f: f.write(page)
    print("built", len(page))
if __name__ == "__main__": main()
