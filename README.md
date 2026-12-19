# Connect Hack

**「やってみたい」を投稿して、一緒に挑戦する仲間を見つける。**

Connect Hack は、プログラミング部 Horizon の部員同士をつなぐマッチングアプリです。Team.Vertical が CIRCLE BATTLE STAGE に向けて開発しています。

たとえば「Python で Discord の通知ボットを作りたい」と投稿すると、「勉強会の開始を Discord で知らせたい」と考えている部員が候補に上がります。お互いが「話してみたい」を選ぶとマッチが成立し、相手の Discord ユーザー名を確認できます。

## 使い方

1. 画面上部で操作する部員を選び、右下の「＋」から作りたいものや学びたいことを **1〜140文字** で投稿します。
2. 「候補」で自分と相手の投稿を見比べ、共通のタグを確認します。
3. 「話してみたい」か「今回はパス」を選びます。送った相手は「リクエストした人」で確認できます。
4. 相手も「話してみたい」を選ぶと、「マッチ」に連絡先が表示されます。そこから Discord で会話を始められます。

自分の投稿は右下のノートから確認・削除できます。現在はデモ用のユーザー切り替え方式で、ログイン認証はありません。

## まずはデモで試す

Node.js 24 と npm があれば、Python や Firebase の設定なしでマッチ成立まで試せます。以下のコマンドは Windows の PowerShell 用です。すべての手順は、このファイルがあるリポジトリ直下から始めます。

```powershell
Set-Location .\frontend
npm ci
npm run dev
```

[デモ画面を開く](http://localhost:5173/?demo=1)

1. 「りく」で「候補」を開き、「ももこ」の「話してみたい」を押します。
2. **同じブラウザタブのまま**、画面上部で「ももこ」に切り替えます。
3. 「いいねされた」を開き、「りく」に「話してみたい」を返します。このタブがない場合は「候補」から返事をします。
4. 「マッチ」に「りく」の Discord ユーザー名 `riku_demo` が表示されれば成功です。

デモは仮の投稿と候補を使います。操作はそのタブ内だけに反映され、ページを再読み込みすると初期状態に戻ります。

## API と Firestore を使って動かす

実際の投稿から候補を探す場合や、2つのブラウザで返事をやり取りする場合はこちらを使います。

### 1. バックエンドの初回準備

Python 3.13 と、Cloud Firestore を有効にした開発用 Firebase プロジェクトを用意します。サービスアカウント鍵を `backend/serviceAccountKey.json` に配置してください。鍵は Git にコミットしないでください。

```powershell
Set-Location .\backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

部員の選択には Firestore の `users` にデータが必要です。すでに用意されている場合はそのまま起動できます。

> [!WARNING]
> `backend/seed.py` は、確認に `yes` と答えると接続先の `users`、`posts`、`candidates`、`likes` を全件削除し、デモデータを入れ直します。通常の起動には不要です。初期化してよい専用環境でのみ、`backend` 内から `.\.venv\Scripts\python.exe seed.py` を実行してください。

### 2. API を起動する

リポジトリ直下で新しいターミナルを開きます。手順1の続きで、すでに `backend` にいる場合は2行目だけ実行します。

```powershell
Set-Location .\backend
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

初回は文章モデルをダウンロードするため、インターネット接続が必要です。起動後に [動作確認用の URL](http://127.0.0.1:8000/) で `{"status":"ok"}` が返ることを確認します。[API ドキュメント](http://127.0.0.1:8000/docs) から各 API を試せます。

### 3. フロントエンドを起動する

API を動かしたまま、別のターミナルで実行します。依存パッケージをインストール済みなら `npm ci` は省略できます。

```powershell
Set-Location .\frontend
npm ci
npm run dev
```

デモ用に Vite を起動済みなら、そのまま使えます。[通常画面](http://localhost:5173/) を **`?demo=1` を付けずに** 開いてください。2つのブラウザで別々の部員を選ぶと、送信側と受信側の両方を確認できます。

## 候補が決まる仕組み

1. 投稿内のキーワードからタグを抽出し、Sentence Transformers の `intfloat/multilingual-e5-small` で本文を数値ベクトルに変換します。
2. 他の部員の投稿と比較し、類似度が基準を満たすものを選びます。共通タグがなくても、文章の意味が近ければ候補になります。
3. 同じ部員の投稿が複数ある場合は最も似ている投稿を採用します。1回の投稿で新しく追加する候補は最大5人です。

## 開発ガイド

| 領域 | 使用技術・関連資料 |
| --- | --- |
| 画面 | [React・TypeScript・Vite](frontend/README.md) |
| API・データ保存 | [Python・FastAPI・Cloud Firestore](backend/README.md) |
| マッチング | [タグ付け・類似度計算・ローカルデモ](backend/README_04_matching.md) |

フロントエンドの静的チェック、ビルド、API 通信のテストは以下で実行できます。

```powershell
Set-Location .\frontend
npm run lint
npm run build
node --test tests/matchingApi.test.mjs
```
