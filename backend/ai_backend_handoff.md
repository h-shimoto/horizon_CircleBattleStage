# ③バックエンド・④投稿分析の受け渡し

③の投稿APIから呼ぶ④の関数は `matching_logic.analyze_and_match(new_user_id, new_text, other_posts)` です。④は新規投稿の分析結果と候補を返し、③がFirestoreへの保存と画面向けの本文取得を担当します。

## ③への変更依頼（接続時）

| ③の担当ファイル | お願いしたい変更 | 理由 |
| --- | --- | --- |
| `backend/main.py` | FastAPIの `lifespan` で、リクエスト受付前に `matching_logic.load_model()` を呼ぶ | 初回投稿時のモデル読み込み待ちを避け、ワーカーごとに一度だけ準備するため |
| `backend/README.md` | 起動時の読み込みを導入したら、初回のモデル取得にはネット接続が必要なことと、[④の動作確認手順](README_04_matching.md)へのリンクを追記する | APIの初回起動に時間がかかる理由と確認先を共有するため |

## 投稿時の呼び出し

④単体で `analyze_and_match()` を呼ぶと、最初の分析時にモデルを読み込みます。事前に `load_model()` を呼んでいる場合も、同じプロセスで読み込み済みのモデルを再利用します。

| 引数 | 型 | ③が渡す値 |
| --- | --- | --- |
| `new_user_id` | `str` | 投稿者のユーザーID（例 `u01`） |
| `new_text` | `str` | 新しい本文。④がベクトル化の際に `query: ` を付けます。 |
| `other_posts` | `list[dict]` | 過去投稿ごとの `post_id`、`user_id`、`tags`、`vector`。投稿がなければ `[]`。 |

③は `posts` のドキュメントの自動IDを `post_id` に入れ、残りの3項目は保存済みの値を渡します。③で投稿者本人を除外し、④でも同じユーザーIDを比較対象から外します。

| 戻り値のキー | 内容 |
| --- | --- |
| `tags` | 新しい本文に付いたタグの文字列リスト |
| `vector` | 新しい本文の384次元ベクトル。Pythonの `list[float]` として返します。 |
| `candidates` | 類似度の高い順の候補リスト。該当者がいなければ `[]`。 |

各候補の `user_id` は相手のID、`post_id` は相手の最も似た投稿のIDです。`similarity` はその投稿とのコサイン類似度、`common_tags` は両投稿に共通するタグです。投稿時期の制限はなく、共通タグが空でも暫定基準値 `0.87` 以上なら候補です。

## ローカルで試せる1組

Python 3.13.3 の仮想環境で、リポジトリのルートから `cd backend` して実行します。例ではランの過去投稿を1件だけ準備します。実際の投稿時はFirestoreから読み戻したタグとベクトルを使います。

```python
from matching_logic import analyze_and_match, analyze_post, load_model

# ローカルの例では、保存済みの過去投稿に相当するデータを用意する。
saved = analyze_post(load_model(), "Discordで勉強会の開始を知らせるボットを作りたい。")
other_posts = [{"post_id": "post_42", "user_id": "u02", **saved}]

# ③がソラの新規投稿を受けたときの呼び出し。モデルの引数は不要。
result = analyze_and_match("u01", "PythonでDiscordの通知ボットを作りたい。", other_posts)
print(result["tags"], len(result["vector"]))
print(result["candidates"])
```

新規投稿のタグは `["python", "Discord", "Bot開発", "自動化"]`、ベクトルは384要素です。`candidates` の出力例を示します。表示用に類似度を小数第4位に丸めています。

```json
[{"user_id": "u02", "post_id": "post_42", "similarity": 0.9378, "common_tags": ["Discord", "Bot開発"]}]
```

## ③が保存する投稿と候補ペア

- `posts` の項目は `user_id`、`text`、`tags`、`vector`、`created_at` です。新規投稿も自動IDを使い、候補の `post_id` と合わせて両方の本文を参照します。
- `candidates` のドキュメントIDは2人のユーザーIDを並べ替えて連結し、どちらから投稿しても同じペアを参照します。
- `likes` は方向別に `自分のID_相手のID` を使います。③が両方向の回答状態を確認します。

④は基準値以上の全員を渡し、③は1投稿につき新しく作るペアだけを最大5人まで数えます。

| 保存時の状態 | ③の処理 | 新規件数 |
| --- | --- | --- |
| ペアがない | 類似度順に、新規5人に達するまで作成 | 作成時に1加算 |
| 既存ペア・双方が未回答 | より似た投稿が来たときに採用投稿・スコア・共通タグを更新 | 加算なし |
| 既存ペア・どちらかが回答済み | これまでの投稿・回答を保持 | 加算なし |

④のテスト `test_six_eligible_members_reach_pair_check` は6人全員が順番に返るところまで確認します。③との接続時は、1位が回答済みの既存ペア、2〜6位が新規の例で、既存の投稿・回答が保たれ、新しいペアが5件増えることを確認します。

## ダミーデータの準備

次の例はメモリ上で投入用のデータを作ります。Firestoreへの書き込みは③との調整後に行います。

```python
from demo_snapshot import prepare_seed_data
from matching_logic import load_model

# usersはドキュメントIDをキーとする辞書。postsは自動IDで登録する文書のリスト。
data = prepare_seed_data(load_model())
print(len(data["users"]), len(data["posts"]))  # 16 17
```

- `users` は `u01`〜`u16` の16人です。各文書は `name`、整数の `grade`、架空のDiscordユーザー名 `contact` を持ちます。
- `posts` は過去投稿17件です。各投稿を通常と同じ関数で分析し、`created_at` には元の日付の日本時間正午を補ったタイムゾーン付き `datetime` を渡します。ローカルの `post_42` 等は検証用です。
- ソラの新規投稿例1件は実演用に分けています。ローカルの `demo_snapshot.json` にはこの1件と検証用IDも含まれます。

## 投入前に③と確認すること

1. 書き込み担当と投入先を決め、③の `test_` データの片付けが済んだことを確認する。
2. 初期投入を部員と過去投稿だけにするか、③の保存処理で候補ペアも作成するか決める。
3. 「今回はパス」も `likes` に記録され、回答済みとして判定できるか確認する。
