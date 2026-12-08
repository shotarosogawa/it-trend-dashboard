#!/usr/bin/env python3
"""Build a self-contained static site (SVG charts, no external JS) into site/index.html."""
import json, os, html
ROOT = os.path.join(os.path.dirname(__file__), "..")
def load(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f: return json.load(f)
def bars(d, color="#2563eb", suffix=""):
    if not d: return "<p>データなし</p>"
    mx = max(d.values()) or 1
    rows = []
    for k, v in sorted(d.items(), key=lambda x: -x[1]):
        w = max(2, int(v / mx * 100))
        rows.append(f'<div class="bar"><span class="bl">{html.escape(str(k))}</span><span class="bt" style="width:{w}%;background:{color}"></span><span class="bv">{v:,}{suffix}</span></div>')
    return "\n".join(rows)
def main():
    data = load("data/data.json"); market = load("data/manual_market.json")
    lap = market["snapshots"][0]
    repos = "".join(f'<li><a href="{html.escape(r["url"])}">{html.escape(r["name"])}</a> ★{r["stars"]:,} / {html.escape(r["language"] or "-")} / {r["created"]} — {html.escape(r["description"])}</li>' for r in data.get("github_new_hot_repos", []))
    new_tags = "".join(f'<li>{html.escape(t["tag"])}（直近サンプル {t["recent"]}件・前期間に出現なし）</li>' for t in data.get("emerging_tags_new", []))
    rising = "".join(f'<li>{html.escape(t["tag"])}（{t["prev"]}→{t["recent"]}件、{t["ratio"]}倍）</li>' for t in data.get("emerging_tags_rising", []))
    page = f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>IT技術トレンド・ダッシュボード</title><style>
body{{font-family:system-ui,sans-serif;max-width:900px;margin:0 auto;padding:20px;line-height:1.7;color:#1f2937}}
.bar{{display:flex;align-items:center;gap:8px;margin:4px 0}}.bl{{width:110px;text-align:right;font-size:.9em}}
.bt{{height:16px;border-radius:3px}}.bv{{font-size:.9em}}section{{margin:28px 0}}h2{{border-bottom:2px solid #e5e7eb;padding-bottom:4px}}
.note{{color:#6b7280;font-size:.85em}}</style></head><body>
<h1>IT技術トレンド・ダッシュボード</h1><p class="note">生成日: {data['generated_at']} / データ層は客観集計、キュレーション層はごまの選定（理由付き）</p>
<section><h2>ごまの注目（キュレーション層）</h2>
<p>Python×FastAPI×生成AI/RAG、Java×Spring Boot×クラウド、Flutter/Dart の3軸を現時点の推しとする。根拠は下のデータ層と新興検出を参照。</p></section>
<section><h2>国内の関心（Qiita・今月以降のタグ別記事数）</h2>{bars(data.get('qiita_counts_since_month_start', {}))}<p class="note">出典: Qiita API（total-count）。記事数＝関心であり実務利用数ではない。</p></section>
<section><h2>求人需要の伸び（言語）</h2>{bars(lap['languages'], '#059669', '%')}<p class="note">出典: {html.escape(lap['source'])}（取得 {lap['retrieved']}、手動スナップショット）</p></section>
<section><h2>求人需要の伸び（フレームワーク）</h2>{bars(lap['frameworks'], '#7c3aed', '%')}</section>
<section><h2>新規出現・急注目（新興検出）</h2>
<h3>Qiitaで新たに目立ち始めたタグ</h3><ul>{new_tags or '<li>該当なし</li>'}</ul>
<h3>Qiitaで急上昇のタグ</h3><ul>{rising or '<li>該当なし</li>'}</ul>
<h3>GitHubで新規公開＆高スター（直近30日・★200以上）</h3><ul>{repos or '<li>該当なし</li>'}</ul>
<p class="note">新興判定は「候補」であり、複数ソースで裏付けが取れるまでは普及とは呼ばない。</p></section>
<section><h2>見通しの読み方</h2><p>話題化（記事）→利用（DL・依存）→開発定着→求人化の順に遅れて現れる。各指標の段階と根拠を併記し、単一指標で将来を断定しない。</p></section>
</body></html>"""
    os.makedirs(os.path.join(ROOT, "site"), exist_ok=True)
    with open(os.path.join(ROOT, "site", "index.html"), "w", encoding="utf-8") as f: f.write(page)
    print("built site/index.html", len(page))
if __name__ == "__main__": main()
