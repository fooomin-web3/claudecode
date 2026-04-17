# WordPress Post Manager for Claude Code

Claude Code（モバイル / デスクトップ / CLI）から、以下 2 サイトの WordPress 投稿を安全に管理するためのリポジトリです。

- Site A: **misonofarmersclub** — https://misonofarmersclub.jp
- Site B: **cryptovalley** — https://cryptovalley.jp

**機密情報（WordPress のアプリケーションパスワード等）はリポジトリに一切コミットしません。** すべて環境変数経由で注入します。

---

## セキュリティ方針

| 情報 | 保管場所 | Git にコミット |
|---|---|---|
| サイト URL、サイト名 | `.claude/settings.json` | ✅ コミット（公開情報） |
| ユーザー名、アプリケーションパスワード | `.claude/settings.local.json`（gitignored）または Claude Code アカウント設定 | ❌ コミットしない |

`.gitignore` で `.env`、`*.env`、`wpmfc.env`、`.claude/settings.local.json` 等を除外済みです。

---

## セットアップ

### 1. WordPress 側でアプリケーションパスワードを発行

各サイトの WP 管理画面にログインし、

**ユーザー → プロフィール → アプリケーションパスワード**

から新しいアプリケーションパスワードを作成します。名前は `claude-code` 等、用途がわかるものに。

発行された **4 文字 × 6 ブロック（半角スペース区切り）のパスワード** をコピーしてください（再表示不可）。

> ⚠️ 通常のログインパスワードは絶対に使わないでください。アプリケーションパスワードは必要に応じていつでも revoke できます。

### 2. Claude Code に認証情報をセット

#### 方法 A: ローカル `settings.local.json`（ローカル CLI / デスクトップ版）

`.claude/settings.local.json.example` をコピーして中身を埋めます：

```bash
cp .claude/settings.local.json.example .claude/settings.local.json
# その後エディタで値を入力
```

`.claude/settings.local.json` は `.gitignore` されているのでコミットされません。

#### 方法 B: アカウント設定（Claude Code モバイル / Web）

Claude Code のアカウント / ワークスペース設定画面から、以下の環境変数を登録します（モバイルアプリからもリポジトリをまたいで永続化される想定）：

| 変数名 | 値 |
|---|---|
| `WP_SITE_A_USER` | misonofarmersclub の WP ユーザー名 |
| `WP_SITE_A_APP_PASS` | misonofarmersclub のアプリケーションパスワード |
| `WP_SITE_B_USER` | cryptovalley の WP ユーザー名 |
| `WP_SITE_B_APP_PASS` | cryptovalley のアプリケーションパスワード |

> URL / ラベル（`WP_SITE_A_URL`, `WP_SITE_B_URL` など）は `.claude/settings.json` 側で既にコミットしてあるので、こちらで設定する必要はありません。

### 3. 接続確認

Claude Code のセッション内（またはローカルシェル）で：

```bash
python3 scripts/wp_post.py --site A --check
python3 scripts/wp_post.py --site B --check
```

`Authenticated as: <name>` と出れば OK。

---

## 使い方

### 最近の投稿を一覧

```bash
python3 scripts/wp_post.py --site A --list
```

### 下書きとして新規投稿

```bash
python3 scripts/wp_post.py --site A \
  --title "記事タイトル" \
  --content "<p>本文 HTML</p>" \
  --status draft
```

### ファイルから本文を読み込んで公開

```bash
python3 scripts/wp_post.py --site B \
  --title "記事タイトル" \
  --content-file drafts/my-post.html \
  --status publish
```

### 既存投稿の更新

```bash
python3 scripts/wp_post.py --site A --update 1234 \
  --title "新しいタイトル" \
  --status publish
```

### オプション一覧

```bash
python3 scripts/wp_post.py --help
```

---

## Claude Code からの使い方（モバイル想定）

モバイルの Claude Code で自然言語で依頼する例：

- 「Site A に "○○" というタイトルで下書き投稿を作って」
- 「cryptovalley の最近の投稿を一覧して」
- 「misonofarmersclub の投稿 #1234 を公開状態に変更して」

Claude Code は上記スクリプトを `scripts/wp_post.py` 経由で呼び出します。

---

## トラブルシューティング

| 症状 | 原因 / 対処 |
|---|---|
| `Missing env vars: WP_SITE_A_APP_PASS` | `settings.local.json` かアカウント設定に値が入っていない |
| `HTTP 401 from ...` | アプリケーションパスワードが間違っている / revoke 済み |
| `HTTP 403 from ...` | ユーザーに投稿権限がない（Contributor 以上が必要） |
| `Network error reaching ...` | サイトが到達不可、または WP REST API が無効化されている |

## パスワードの revoke / ローテーション

万が一認証情報が漏洩した場合、またはアプリケーションパスワードを無効化したい場合：

1. WP 管理画面 → ユーザー → プロフィール → アプリケーションパスワード
2. 該当のアプリケーションパスワードの **Revoke** をクリック
3. 必要なら新しいパスワードを発行し、Claude Code 側の環境変数を更新

---

## ファイル構成

```
.
├── .claude/
│   ├── settings.json                    # サイト URL / ラベル（公開情報）
│   └── settings.local.json.example      # 認証情報のテンプレート（コピーして使う）
├── .gitignore                           # 機密ファイルの除外設定
├── README.md                            # このファイル
└── scripts/
    └── wp_post.py                       # WordPress REST API ヘルパー
```
