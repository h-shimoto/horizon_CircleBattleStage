# Connect Hack

**「やってみたい」を投稿して、一緒に挑戦する仲間を見つけよう。**

Connect Hack は、プログラミング部 Horizon の部員が、作りたいものや学びたいことをきっかけにつながるアプリです。CIRCLE BATTLE STAGE に向けて Team.Vertical が開発しました。

> **りく**　PythonでDiscordの通知ボットを作りたい。
>
> **ももこ**　Discordで勉強会の開始を知らせるボットを作りたい。

こんな投稿をした二人に、お互いの投稿と共通タグを表示します。双方が「話してみたい」を選ぶとマッチが成立し、相手の Discord ユーザー名を確認できます。

## まずは一人で試す

**Node.js 24 と npm** があれば、上の二人のやり取りを試せます。Firebase の鍵や Python は不要です。以下のコマンドは Windows の PowerShell 用です。

初めて取得する場合は、作業したいフォルダで次を実行します。すでに取得済みなら、`frontend` と `backend` が並ぶフォルダを開いてください。

```powershell
git clone --branch main https://github.com/h-shimoto/horizon_CircleBattleStage.git
Set-Location .\horizon_CircleBattleStage
```

リポジトリ直下からフロントエンドを起動します。

```powershell
Set-Location .\frontend
npm ci
npm run dev
```

[デモ画面を開く](http://localhost:5173/?demo=1) と、画面上部に「デモ中」と表示されます。

1. **りく**で「候補」を開き、ももこの「話してみたい」を押します。
2. 右下の **👍「リクエストした人」** を開くと、ももこが返事待ちの一覧に表示されます。
3. 一覧を閉じ、**同じブラウザタブのまま**、画面上部のユーザーを **ももこ** に切り替えます。
4. **「リクエスト」** タブで、りくの「話してみたい」を押します。
5. 成立画面で「マッチ一覧を見る」を押し、りくの Discord ユーザー名 `riku_demo` を確認します。

デモはあらかじめ用意した候補を使います。操作はそのタブだけに反映され、再読み込みすると初期状態に戻ります。自分の投稿から候補を探したり、別の端末とやり取りしたりする場合は、下の API 接続手順に進んでください。

## 画面の見方

| 操作する場所 | できること |
| --- | --- |
| 右下の「＋」 | やってみたいことを1〜140文字で投稿する |
| 候補 | 自分と相手の投稿や共通タグを見比べ、「話してみたい」か「今回はパス」を選ぶ |
| リクエスト | 自分に「話してみたい」を送ってくれた部員に返事をする |
| 右下の👍 | 自分から送って返事を待っている相手と送信日時（日本時間）を確認する。相手が返事をすると一覧から消える |
| マッチ | お互いに「話してみたい」を選んだ部員の Discord ユーザー名を確認する |
| 右下のノート | 自分の投稿を確認・削除する |

API 接続時は、未回答のリクエスト数と未読のマッチ数が各タブに表示されます。画面を開いている間は、サーバーから変更通知を受けて一覧を更新します。

## API と Firestore を使って試す

フロントエンドを起動したまま、**別のターミナルをリポジトリ直下で開きます**。現在は画面上部で操作する部員を選ぶ方式で、ログイン認証はありません。体験には架空の連絡先を使ってください。

### 1. 初回の準備

Python 3.13 と Cloud Firestore を有効にした開発用 Firebase プロジェクトを用意します。サービスアカウント鍵は `backend/serviceAccountKey.json` に配置し、Git にコミットしないでください。

```powershell
Set-Location .\backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

部員選択には Firestore の `users` にデータが必要です。チームのデータがすでに入っている場合は、そのまま手順2へ進みます。

> [!WARNING]
> `seed.py` は、確認に `yes` と答えると、接続先の `users`、`posts`、`candidates`、`likes` を全件削除してデモデータを入れ直します。通常の起動には不要です。初期化してよい専用環境でのみ、`backend` 内から `.\.venv\Scripts\python.exe seed.py` を実行してください。

### 2. API を起動する

`backend` フォルダで実行します。初回は文章モデルのダウンロードにインターネット接続が必要です。

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

[API の起動確認](http://127.0.0.1:8000/) で `{"status":"ok"}` が返ったら、[通常画面](http://localhost:5173/) を開きます。URL に `?demo=1` が付いていると、引き続きタブ内のデモで動作します。

### 3. 二人でマッチを試す

同じ Firestore に接続した二つのブラウザで、それぞれ別の部員を選びます。別々の PC を使う場合は、各 PC でフロントエンドと API を起動します。

デモ用の初期データがある場合は、次の順に未使用のゲストで投稿してみてください。

| 投稿順 | ユーザー | 投稿例 |
| --- | --- | --- |
| 1 | A01 ゲスト | Unityで2Dのアクションゲームを作りたい。 |
| 2 | B01 ゲスト | Unityでキャラクターがジャンプする2Dゲームを作りたい。 |

B01 の「候補」に A01 が表示されたら「話してみたい」を押します。A01 の「リクエスト」から同じ返事をすると、両方の「マッチ」に相手が表示されます。候補は既存の投稿や返事によって変わります。体験者が交代するときは、[ゲストの割り当てと投稿例](backend/README_04_matching.md#3台のpcで体験者を交代する)を参照してください。

## 候補が決まる仕組み

1. 投稿からキーワードでタグを抽出し、Sentence Transformers の `intfloat/multilingual-e5-small` で本文をベクトルに変換します。
2. 他の部員の投稿とのコサイン類似度を計算します。共通タグがなくても、文章の意味が近く、類似度が基準値（`0.8725`）以上なら候補になります。
3. 同じ部員の投稿が複数ある場合は、最も似ている投稿を採用します。**1回の投稿で新たに追加する候補は最大5人**です。

## 開発者向けの資料

| 領域 | 使用技術 | 資料 |
| --- | --- | --- |
| フロントエンド | React・TypeScript・Vite | [画面と API の連携](frontend/README.md) |
| バックエンド | Python・FastAPI・Cloud Firestore | [環境構築](backend/README.md) / [API 一覧（起動中のみ）](http://127.0.0.1:8000/docs) |
| マッチング | Sentence Transformers・NumPy | [候補抽出とローカルデモ](backend/README_04_matching.md) |

フロントエンドのチェックは `frontend` フォルダで実行します。通信を模擬するテストには Firebase の鍵は不要です。

```powershell
npm run lint
npm run build
node --test tests/matchingApi.test.mjs
```

マッチングの単体テストは、初回の準備を済ませた `backend` フォルダで実行します。

```powershell
.\.venv\Scripts\python.exe -B -m unittest -v
```
