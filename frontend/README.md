# Horizon Hub フロントエンド

React・TypeScript・Viteで作るチーム開発用のひな形です。

## 起動

Node.js 24を使います。

```sh
npm ci
npm run dev
```

http://localhost:5173 を開くと、`GET http://127.0.0.1:8000/users` で部員を取得します。画面上部から名前と学年を確認して操作するユーザーを選べます。接続に失敗した場合は、APIの起動後に「再読み込み」を押すか、「仮ユーザーで試す」でデモを開始できます。

## 画面の実装場所

- 投稿フォームは `src/pages/PostPage.tsx`
- 候補一覧と返事ボタンは `src/pages/CandidatesPage.tsx`
- マッチ一覧は `src/pages/MatchesPage.tsx`

共通メニューと操作ユーザーの選択は `src/App.tsx` にあります。APIから取得した部員で投稿すると、選択中の `user_id` と本文 `text` を `POST /posts` に送ります。201 と `post_id` を確認すると下書きが消え、候補画面に移動します。

## 候補・返事とマッチ一覧

- 投稿後や候補画面を開いた時に `GET /candidates?user_id=...` で候補を取得します。共通タグと並び順はAPIの結果を使います。
- 返事は `POST /likes` に `from_user_id`、`to_user_id`、`answer`（`like` または `pass`）を送ります。保存成功（201 と `like_id`）または回答済み（409）でそのカードを消します。通信エラーのときは再読み込みで保存状況を確認できます。
- マッチ成立判定（F7-1）とマッチ一覧API（F8-1）はバックエンドで実装予定です。マッチ一覧は暫定で `GET /matches?user_id=...` を呼び、成立した相手の `name` と `contact` を含む配列を表示します。APIの仕様が確定したら `src/matchingApi.ts` と照合してください。APIが未提供の場合は取得エラーを表示します。空配列のときだけ成立0件と表示します。
- 相手の操作を反映したいときは、一覧の再読み込みボタンを押してください。

「仮ユーザーで試す」では投稿・返事・マッチ判定はタブ内で完結します。双方が「話してみたい」を選ぶと架空のDiscord名が表示されます。

## 確認

Node.js 24 で以下を実行します。APIのテストでは通信を模擬するので鍵は不要です。

```sh
npm run lint
npm run build
node --test tests/matchingApi.test.mjs
```
