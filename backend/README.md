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

## AI（④）について
- 初回の起動時に文章モデル（intfloat/multilingual-e5-small）をダウンロードするので、ネット接続が必要。起動に時間がかかる
- ④の動作確認の手順は [README_04_matching.md](README_04_matching.md)
