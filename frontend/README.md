# Horizon Hub フロントエンド

React・TypeScript・Viteで作るチーム開発用のひな形です。

## 起動

Node.js 24を使います。

```sh
npm ci
npm run dev
```

端末に表示されたURLを開くと、投稿・候補・マッチ一覧を切り替えられます。ユーザー切り替えには架空のAさん・Bさんを使います。

## 画面の実装場所

- 投稿フォームは `src/pages/PostPage.tsx`
- 候補一覧と返事ボタンは `src/pages/CandidatesPage.tsx`
- マッチ一覧は `src/pages/MatchesPage.tsx`

共通メニューと操作ユーザーの選択は `src/App.tsx` にあります。現段階は画面のひな形です。

```sh
npm run lint
npm run build
```
