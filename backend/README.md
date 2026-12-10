# バックエンド（FastAPI）

## 必要なもの
- Python 3.13

## 初回の準備
cd backend
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

## 起動
cd backend
.venv\Scripts\Activate.ps1
uvicorn main:app --reload

## 動作確認
- http://127.0.0.1:8000 に {"status":"ok"} が表示される
- http://127.0.0.1:8000/docs でAPIを試せる

`POST /api/candidate-tags` は、操作中のユーザーの投稿本文 `post` と、候補者IDをキーにした投稿本文のマップ `candidates` を受け取ります。本文からタグを抽出し、候補者ごとの共通タグを `common_tags` に返します。共通タグがなければ、その候補者の値は空配列です。
