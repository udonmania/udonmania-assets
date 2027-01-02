# ヨリミチ（ポータル）Step1

- 生成: `python3 build.py` → `dist/`
- 入り口演出＋トップ: `entrance/`（B案・アニメ調、Flow動画2本）
- お店: `data/shops/*.json`（1件1ページ。`"sample": true` は掲載イメージ扱い）
- グッズ: `data/items/*.json`
- フォーム: `functions/api/form.js`（Cloudflare Pages Functions）

## Cloudflare Pages の設定（公開はユーザー本人の判断で）
- ルートディレクトリ: `portal`
- ビルドコマンド: `python3 build.py`
- 出力ディレクトリ: `dist`
- 環境変数: `FORM_WEBHOOK_URL`（フォームの通知先。管理画面でのみ設定）
- 独自ドメイン: yorimichi-sakaba.com（検索エンジン公開済み・sitemap.xml あり）

## 公開前に埋める箇所（［ ］で表示）
- 問い合わせ用メールアドレス
- 税区分（9,800円が税込か税別か）、支払方法・時期、解約条件
- アクセス解析ツール、制定日
- フォーム通知先: Cloudflare の Secret FORM_WEBHOOK_URL（Googleスプレッドシート「ヨリミチ_フォーム受付」のApps Script）
