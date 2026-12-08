# IT技術トレンド・ダッシュボード（GitHub Pages運用版）

無料ソースだけで、週次自動更新する静的ダッシュボード。

## 構成
- `scripts/collect.py` — Qiita API（関心＋新興タグ検出）と GitHub Search API（新規＆高スターrepo検出）。標準ライブラリのみ、認証不要。
- `scripts/build_site.py` — `data/data.json` と手動スナップショット `data/manual_market.json` から `site/index.html` を生成（外部JSなし）。
- `.github/workflows/update.yml` — 毎週月曜 09:00 JST に収集→生成→データコミット→Pagesデプロイ。

## セットアップ（初回のみ）
1. このフォルダの中身を新しいGitHubリポジトリにpushする。
2. リポジトリ Settings → Pages → Source を「GitHub Actions」にする。
3. Actions タブから `update-dashboard` を手動実行（workflow_dispatch）して初回デプロイを確認する。

## 新興検出の考え方
- Qiita: 直近14日のタグ頻度を前期間（60〜14日前）のサンプルと比較。前期間ゼロ＝新規候補、2倍以上＝急上昇候補。いずれも「候補」であり、単独で普及とは判定しない。
- GitHub: 直近30日に作成され★200以上のリポジトリを「新規出現＆注目度高」として列挙。スターは注目であり採用ではない。
- 判定の格上げ条件: 複数ソースでの裏付け＋継続（次回以降のスナップショットでも残ること）。

## 注意
- 求人データは公開集計の手動スナップショットのみ（自動収集はしない）。出典・取得日は `data/manual_market.json` に記録。
- ダウンロード数等の解釈注意は成立性レポート参照。
