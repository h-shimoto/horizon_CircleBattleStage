# ③バックエンド・④投稿分析の受け渡し

③の投稿APIから呼ぶ④の関数は `matching_logic.analyze_and_match(new_user_id, new_text, other_posts)` です。④は新規投稿の分析結果と候補を返し、③がFirestoreへの保存と画面向けの本文取得を担当します。

## ③への変更依頼（接続時）

| ③の担当ファイル | お願いしたい変更 | 理由 |
| --- | --- | --- |
| `backend/main.py` | 投稿APIの仮関数を `from matching_logic import analyze_and_match, load_model` に切り替え、FastAPIの `lifespan` で受付前に `load_model()` を呼ぶ | ④の分析結果を取得し、ワーカーごとに一度だけモデルを準備するため |
| `backend/main.py` | 過去投稿の `user_id`、`tags`、`vector` を取得する際は欠けた項目を `dict.get()` で受け取るか、その投稿を除外する | 直接参照すると④に渡す前に `KeyError` で投稿処理が止まるため |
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

各候補の `user_id` は相手のID、`post_id` は相手の最も似た投稿のIDです。`similarity` はその投稿とのコサイン類似度、`common_tags` は両投稿に共通するタグです。投稿時期の制限はなく、共通タグが空でも暫定基準値 `0.8725` 以上なら候補です。④で判定済みなので、③で再度基準値を適用する必要はありません。

④はID・タグ・ベクトルが不正な過去投稿だけを除外し、除外件数をログに残します。全件除外された場合も新しい投稿の分析結果と空の候補リストを返します。新しい投稿のベクトルが不正なら `ValueError` で処理を止めます。既存の投稿や候補ペアを④が削除することはありません。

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
- `likes` は方向別に `自分のID_相手のID` を使います。③が両方向を確認し、「話してみたい」「今回はパス」のどちらも回答済みとして扱います。

④は基準値以上の全員を渡し、③は1投稿につき新しく作るペアだけを最大5人まで数えます。

| 保存時の状態 | ③の処理 | 新規件数 |
| --- | --- | --- |
| ペアがない | 類似度順に、新規5人に達するまで作成 | 作成時に1加算 |
| 既存ペア・双方が未回答 | より似た投稿が来たときに採用投稿・スコア・共通タグを更新 | 加算なし |
| 既存ペア・どちらかが回答済み | これまでの投稿・回答を保持 | 加算なし |

④のテスト `test_six_eligible_members_reach_pair_check` は6人全員が順番に返るところまで確認します。③との接続時は、1位が回答済みの既存ペア、2〜6位が新規の例で、既存の投稿・回答が保たれ、新しいペアが5件増えることを確認します。

## ③が受け取る初期データ

④が生成した [backend/seed_data.json](seed_data.json) を使います。③がFirestoreへの書き込み、候補作成、初期状態へのリセットを担当します。データを更新する際は④の[初期データの出力手順](README_04_matching.md#③に渡す初期データを作る)を参照してください。

| JSONのキー | 形 | Firestoreでの扱い |
| --- | --- | --- |
| `users` | `u01`〜`u16` をキーに持つ辞書。各部員は `name`、整数の `grade`、架空のDiscordユーザー名 `contact` を持つ | キーをそのまま部員のドキュメントIDに使う |
| `posts` | 過去投稿17件の配列。各投稿は `user_id`、`text`、`tags`、384要素の `vector`、`created_at` を持つ | 投稿IDを自動発行し、保存後のIDを使って③が候補を作る |

`created_at` は時差付きのISO 8601文字列です。日付だけの原稿に日本時間の正午を補い、例えば `2026-10-05T12:00:00+09:00` としています。③の取り込み処理では、Firestoreへの保存前にタイムゾーン付きの日時型に戻します。

```python
import json
from datetime import datetime
from pathlib import Path

# backendフォルダーを作業ディレクトリにして、同梱のJSONを読み込む。
data = json.loads(Path("seed_data.json").read_text(encoding="utf-8"))
for post in data["posts"]:
    post["created_at"] = datetime.fromisoformat(post["created_at"])
print(len(data["users"]), len(data["posts"]))  # 16 17
```

③の `test_` データを片付けた後、初期データを投入します。ソラの新規投稿例は実演用に分けています。ローカル再生用の `demo_snapshot.json` にはこの1件と検証用IDも入ります。
