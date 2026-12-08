#!/usr/bin/env python3
"""Build a self-contained static site into site/index.html. No external JS/CSS."""
import json, os, html
ROOT = os.path.join(os.path.dirname(__file__), "..")
def load(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f: return json.load(f)
def bars(d, cls="", suffix=""):
    if not d: return "<p class='muted'>データなし</p>"
    mx = max(d.values()) or 1
    rows = []
    for k, v in sorted(d.items(), key=lambda x: -x[1]):
        w = max(3, round(v / mx * 100, 1))
        rows.append(f'<div class="bar"><span class="bl">{html.escape(str(k))}</span><span class="track"><span class="fill {cls}" style="width:{w}%"></span></span><span class="bv">{v:,}{suffix}</span></div>')
    return "\n".join(rows)
PICKS = [
 ("Python × FastAPI × 生成AI/RAG", "p1", "求人伸びは言語3位・FW1位、Qiitaでも生成AIタグが急拡大。関心・利用・求人が三拍子そろった本命軸。", "見通し: RAG/AIエージェントの実装需要は当面拡大。評価設計までできる人が次の差別化点。"),
 ("Java × Spring Boot × クラウド", "p2", "言語4位・FW2位の伸び。派手さはないが基幹系の更新とクラウド移行という実需の厚みが違う。", "見通し: 急騰はしないが底堅い。AWS×IaCを足すと単価帯が上がる。"),
 ("Flutter / Dart", "p3", "言語2位の伸び率。モバイル人材の供給不足（Kotlin/Swiftも需要指数上位）とセットで読む。", "見通し: クロスプラットフォーム化の追い風。供給が増える前の先行優位が狙える。"),
]
def main():
    data = load("data/data.json"); market = load("data/manual_market.json")
    lap = market["snapshots"][0]; doda = market["snapshots"][1]["values"]
    picks = "".join(f'<article class="pick {c}"><h3>{html.escape(t)}</h3><p>{html.escape(b)}</p><p class="outlook">{html.escape(o)}</p></article>' for t, c, b, o in PICKS)
    repos = "".join(f'<li><a href="{html.escape(r["url"])}">{html.escape(r["name"])}</a> <span class="chip">★{r["stars"]:,}</span> <span class="muted">{html.escape(r["language"] or "-")} / {r["created"]}</span><br><span class="muted">{html.escape(r["description"])}</span></li>' for r in data.get("github_new_hot_repos", [])[:10])
    new_tags = "".join(f'<li><strong>{html.escape(t["tag"])}</strong> <span class="muted">直近サンプル {t["recent"]}件・前期間に出現なし</span></li>' for t in data.get("emerging_tags_new", []))
    rising = "".join(f'<li><strong>{html.escape(t["tag"])}</strong> <span class="muted">{t["prev"]}→{t["recent"]}件（{t["ratio"]}倍）</span></li>' for t in data.get("emerging_tags_rising", []))
    kpis = "".join(f'<div class="kpi"><span class="kv">{v}</span><span class="kl">{html.escape(k)}</span></div>' for k, v in doda.items())
    page = f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>IT技術トレンド・ダッシュボード</title><style>
:root{{--ink:#0f172a;--mut:#64748b;--line:#e2e8f0;--bg:#f8fafc;--card:#fff;--teal:#0d9488;--amber:#d97706;--violet:#7c3aed;--blue:#2563eb}}
*{{box-sizing:border-box}}body{{font-family:"Hiragino Kaku Gothic ProN",system-ui,sans-serif;margin:0;background:var(--bg);color:var(--ink);line-height:1.75}}
header{{background:linear-gradient(120deg,#0f172a,#134e4a);color:#fff;padding:36px 20px 28px}}
.wrap{{max-width:960px;margin:0 auto;padding:0 20px}}header .wrap{{padding:0}}
h1{{margin:0 0 6px;font-size:1.7rem}}.sub{{color:#cbd5e1;font-size:.9rem;margin:0}}
main{{padding:8px 0 40px}}section{{margin:26px 0}}h2{{font-size:1.15rem;border-left:5px solid var(--teal);padding-left:10px;margin:0 0 14px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px;box-shadow:0 1px 3px rgba(15,23,42,.05)}}
.picks{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px}}
.pick{{background:var(--card);border:1px solid var(--line);border-top:5px solid var(--teal);border-radius:14px;padding:16px 18px}}
.pick.p2{{border-top-color:var(--blue)}}.pick.p3{{border-top-color:var(--violet)}}.pick h3{{margin:0 0 8px;font-size:1rem}}
.pick p{{margin:0 0 8px;font-size:.92rem}}.outlook{{color:var(--mut);font-size:.88rem;border-top:1px dashed var(--line);padding-top:8px}}
.bar{{display:flex;align-items:center;gap:10px;margin:7px 0}}.bl{{width:110px;text-align:right;font-size:.88rem;white-space:nowrap}}
.track{{flex:1;background:#eef2f7;border-radius:999px;height:16px;overflow:hidden}}.fill{{display:block;height:100%;border-radius:999px;background:var(--blue)}}
.fill.job{{background:var(--teal)}}.fill.fw{{background:var(--violet)}}.bv{{font-size:.88rem;font-variant-numeric:tabular-nums;min-width:56px}}
.kpis{{display:flex;gap:14px;flex-wrap:wrap}}.kpi{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 18px;display:flex;flex-direction:column}}
.kv{{font-size:1.5rem;font-weight:700;color:var(--teal)}}.kl{{font-size:.8rem;color:var(--mut)}}
ul.radar{{list-style:none;padding:0;margin:0}}ul.radar li{{padding:9px 0;border-bottom:1px dashed var(--line)}}ul.radar li:last-child{{border-bottom:none}}
.chip{{background:#fef3c7;color:#92400e;border-radius:999px;padding:1px 9px;font-size:.8rem}}
.muted,.note{{color:var(--mut);font-size:.85rem}}a{{color:var(--blue);text-decoration:none}}a:hover{{text-decoration:underline}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px}}
footer{{color:var(--mut);font-size:.82rem;padding:18px 0 30px;border-top:1px solid var(--line)}}
</style></head><body>
<header><div class="wrap"><h1>IT技術トレンド・ダッシュボード</h1><p class="sub">生成日: {data['generated_at']} ／ データ層は客観集計、キュレーション層はごまの選定（理由付き）／ 無料ソースのみ・週次自動更新</p></div></header>
<main class="wrap">
<section><h2>ごまの注目（キュレーション層）</h2><div class="picks">{picks}</div></section>
<section><h2>市場の地合い</h2><div class="kpis">{kpis}</div><p class="note">出典: doda 転職求人倍率レポート（取得 2026-12-08）。倍率はdoda登録者を母集団とする独自定義。</p></section>
<section><h2>国内の関心（Qiita・今月以降のタグ別記事数）</h2><div class="card">{bars(data.get('qiita_counts_since_month_start', {}))}<p class="note">出典: Qiita API（total-count）。記事数＝関心であり、実務利用数ではない。</p></div></section>
<section><h2>求人需要の伸び（言語）</h2><div class="card">{bars(lap['languages'], 'job', '%')}<p class="note">出典: {html.escape(lap['source'])}（取得 {lap['retrieved']}、手動スナップショット）</p></div></section>
<section><h2>求人需要の伸び（フレームワーク）</h2><div class="card">{bars(lap['frameworks'], 'fw', '%')}</div></section>
<section><h2>新規出現レーダー（新興検出）</h2><div class="grid2">
<div class="card"><h3>新たに目立ち始めたタグ</h3><ul class="radar">{new_tags or '<li>該当なし</li>'}</ul></div>
<div class="card"><h3>急上昇タグ</h3><ul class="radar">{rising or '<li>該当なし</li>'}</ul></div></div>
<div class="card" style="margin-top:14px"><h3>GitHub・新規公開＆高スター（直近30日）</h3><ul class="radar">{repos or '<li>該当なし</li>'}</ul>
<p class="note">スターは注目の指標であり採用実績ではない。新規高スターにはスター操作が疑われるものも混ざるため、候補として扱い、複数ソースで裏付けが取れるまでは「普及」とは呼ばない。</p></div></section>
<section><h2>見通しの読み方</h2><div class="card"><p style="margin:0">話題化（記事）→ 利用（ダウンロード・依存）→ 開発の定着 → 求人化、の順に遅れて現れる。各指標の段階と根拠を併記し、単一指標で将来を断定しない。</p></div></section>
</main><footer><div class="wrap">データ: Qiita API / GitHub Search API / LAPRAS・doda公開集計（手動スナップショット）。本ページは動向把握を目的とし、厳密な市場推計ではない。</div></footer>
</body></html>"""
    os.makedirs(os.path.join(ROOT, "site"), exist_ok=True)
    with open(os.path.join(ROOT, "site", "index.html"), "w", encoding="utf-8") as f: f.write(page)
    print("built", len(page))
if __name__ == "__main__": main()
