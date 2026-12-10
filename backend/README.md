# バックエンド（FastAPI）

## 必要なもの

- Python 3.13（④の検証環境は `3.13.3`）

## 初回の準備

WindowsのPowerShellで、リポジトリのルートから実行します。すでに仮想環境を有効にしている場合は、`cd backend` と最後のインストールだけで進められます。

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 起動

仮想環境が有効な状態で、`backend` フォルダーから実行します。

```powershell
python -m uvicorn main:app --reload
```

## 動作確認

- `http://127.0.0.1:8000/` を開くと `{"status":"ok"}` が表示されます。
- `http://127.0.0.1:8000/docs` でAPIを試せます。

候補カードのタグと類似度をローカルで確認する手順は、[④ 投稿のタグ付けとマッチング](README_04_matching.md)にあります。
