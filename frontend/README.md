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

共通メニューと操作ユーザーの選択は `src/App.tsx` にあります。投稿・返事は開いているタブ内で管理し、ページの再読み込みで初期状態に戻ります。APIから取得した部員は、このタブで投稿すると他の部員の候補に表示されます。架空のDiscord名は仮ユーザー同士のマッチでのみ表示されます。

```sh
npm run lint
npm run build
```
