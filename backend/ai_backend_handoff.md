# ③バックエンド・④投稿分析の受け渡し

[PR #14 の `POST /posts`](https://github.com/h-shimoto/horizon_CircleBattleStage/blob/afd66f66bd1c1c02432f9dc7f116c879d7ad2e6d/backend/main.py#L81-L134) では、④の投稿分析と候補抽出の間に、③が Firestore への保存と読み込みを行います。2人が同時に投稿した場合でも、各自の投稿を先に保存しておけば、後から読み込む側は相手の投稿を比較できます。

## 起動から投稿保存、候補抽出まで

FastAPI の `lifespan` で、リクエストの受付前に `load_model()` を呼びます。投稿時にもう一度呼んでも同じプロセスでは準備済みのモデルを再利用します。初回のモデル取得にはインターネット接続が必要です。

| 順番 | 担当と処理 | 受け渡すデータ |
| --- | --- | --- |
| 1 | ④の `analyze_post(load_model(), text)` | 新規投稿の本文を受け取り、`tags`（文字列のリスト）と `vector`（384個の数値のリスト）を含む辞書を返す。ベクトル化の際に④が `query: ` を付ける |
| 2 | ③が `new_post` を `posts` に保存 | `user_id`、`text`、`tags`、`vector`、`created_at` を保存し、Firestore が発行した投稿IDを控える |
| 3 | ③が保存後に `posts` を読み、`other_posts` を作成 | 本人の投稿と上記5項目のいずれかが欠けた投稿を除外する。各要素はドキュメントIDを使った `post_id` と、保存済みの `user_id`、`tags`、`vector` を持つ辞書 |
| 4 | ④の `find_candidates(new_post, other_posts, threshold=DEMO_THRESHOLD)` | 相手ごとに最も似た投稿を1件選び、基準値以上の候補を類似度順のリストで返す。該当者がいなければ `[]` |
| 5 | ③が `save_candidates(post_ref.id, new_post, candidates)` を呼ぶ | 既存ペアと回答状況を確認して候補を保存する。投稿APIが画面に返すのは新規投稿の `post_id` |

各候補の `user_id` と `post_id` は相手のIDと採用した過去投稿のIDです。`similarity` はコサイン類似度、`common_tags` は採用した投稿と新規投稿の共通タグです。投稿時期に制限はなく、共通タグが空でも基準値以上なら候補に含めます。

基準値は [matching_logic.py](matching_logic.py) の `DEMO_THRESHOLD`（暫定値 `0.8725`）で管理します。③はこの定数を直接使います。④が定数名や `load_model`、`analyze_post`、`find_candidates` の名前・引数・戻り値を変更する場合は、先に③と相談します。

### 不正な投稿の扱い

④は本人の投稿を再度除き、ID・タグ・ベクトルが不正な過去投稿を飛ばして除外件数を記録します。既存データは削除しません。新規投稿のベクトルは分析時に384次元かを確認し、候補抽出時に長さがゼロでないか、有限かを確認します。後者で `ValueError` が発生した場合、③はすでに新規投稿を保存しています。

## ローカルで試せる1組

Python 3.13.3 の仮想環境で `backend` に移動し、Python で次の例を実行します。Firestore の代わりにメモリ上の辞書を使います。投稿IDはこの例のために指定しています。

```python
from matching_logic import DEMO_THRESHOLD, analyze_post, find_candidates, load_model

# API起動時に相当するモデルの準備と、ランの過去投稿の登録。
model = load_model()
saved = analyze_post(model, "Discordで勉強会の開始を知らせるボットを作りたい。")
posts = {"post_42": {"user_id": "u02", **saved}}

# ソラの本文を分析し、比較に必要な項目を先に保存する。
analysis = analyze_post(load_model(), "PythonでDiscordの通知ボットを作りたい。")
new_post = {"user_id": "u01", **analysis}
posts["post_100"] = new_post

# 保存後に本人以外の投稿を読み、保存済みのタグとベクトルを使う。
other_posts = [
    {"post_id": post_id, **post}
    for post_id, post in posts.items()
    if post["user_id"] != new_post["user_id"]
]
candidates = find_candidates(new_post, other_posts, threshold=DEMO_THRESHOLD)
print(analysis["tags"], len(analysis["vector"]))
print(candidates)
```

[ローカルデモ](README_04_matching.md#ローカルデモの保存と再生) の `--text` では、保存を挟まずに `analyze_and_match(new_user_id, new_text, other_posts)` を呼びます。この一括関数は `tags`、`vector`、`candidates` を1つの辞書にまとめて返します。

上の例で新規投稿のタグは `["python", "Discord", "Bot開発", "自動化"]`、ベクトルは384要素です。次の候補例では表示用に類似度を小数第4位に丸めています。

```json
[{"user_id": "u02", "post_id": "post_42", "similarity": 0.9378, "common_tags": ["Discord", "Bot開発"]}]
```

## ③が保存する投稿と候補ペア

- `candidates` のドキュメントIDは2人のユーザーIDを並べ替えて `_` でつなぎます。たとえばソラとランはどちらから投稿しても `u01_u02` です。
- ③はペアに `user_ids`、`similarity`、`common_tags`、`posts` を保存します。ペア内の `posts` は各ユーザーIDをキーにして、その人の `post_id`、`text`、`created_at` を保持します。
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
