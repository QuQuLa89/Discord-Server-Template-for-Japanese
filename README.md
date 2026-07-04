# Discord セットアップボット

このボットは `/setup` でサーバーのカテゴリ/チャンネル/ロールを作成し、招待リンクを投稿します。

## 必要条件

- Python 3.10 以上
- discord.py 2.x
- python-dotenv

## インストール

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## トークン設定

1. https://discord.com/developers/applications で使用したいbotをApplicationsから選択。「bot」項目のUser nameの下にあるTokenからボットトークンをコピー
2. `.env.example` をコピーして `.env` を作成し、`DISCORD_BOT_TOKEN=` の後にボットトークンを貼り付け（`.env` は Git にコミットしないこと）

## 起動

```powershell
python bot.py
```

## 使い方

- 管理者権限でボットを招待する
- サーバー内で `/setup` を実行する

## 挙動

- 同名のカテゴリ/チャンネルが存在する場合は停止し、詳細をターミナルに出力します。
- `bot.py` に定義されたカテゴリ/チャンネル/ロールを作成します。
- 権限はカテゴリに設定し、チャンネルに同期します。
- Welcome カテゴリは Admin/Moderator 以外は書き込み不可です。
- 無期限の招待リンクを作成し `├招待コード` に投稿します。
- 成功時はコマンド実行チャンネルに `setup done` を送信し、ターミナルにも出力します。

## 注意

- `/setup` は管理者権限が必要です。
- `Member`/`Moderator` ロールは自動付与されません。
