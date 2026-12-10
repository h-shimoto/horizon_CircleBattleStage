# Horizon Hub フロントエンド

React・TypeScript・Viteで作るチーム開発用のひな形です。

## 起動

Node.js 24を使います。共通タグを表示するには、[バックエンドの準備手順](../backend/README.md)に沿って仮想環境と依存関係を用意し、`backend` ディレクトリで以下を実行してください。

```sh
uvicorn candidate_tags_app:app --reload
```

続いて、別のターミナルで `frontend` ディレクトリを開きます。

```sh
npm ci
npm run dev
```

端末に表示されたURLを開くと、投稿・候補・マッチ一覧を切り替えられます。ユーザー切り替えには架空の部員「りく」・「あおい」を使います。

## 画面の実装場所

- 投稿フォームは `src/pages/PostPage.tsx`
- 候補一覧と返事ボタンは `src/pages/CandidatesPage.tsx`
- マッチ一覧は `src/pages/MatchesPage.tsx`

共通メニューと操作ユーザーの選択は `src/App.tsx` にあります。投稿・返事は開いているタブの仮データに反映され、再読み込みで初期状態に戻ります。両方のユーザーで「話してみたい」を選ぶと、マッチ画面に架空のDiscord名が表示されます。

```sh
npm run lint
npm run build
```
