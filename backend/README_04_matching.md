# ④ 投稿のタグ付けとマッチング

部員が「やってみたいこと」を投稿したときに、他の部員の過去投稿から興味の近い相手を探します。タグは候補カードで共通点を説明するために使い、候補の順位は本文のコサイン類似度で決めます。

## ローカルで試す

Python 3.13.3 の仮想環境を有効にして、リポジトリのルートから実行します。初回は文章モデル `intfloat/multilingual-e5-small` のダウンロードにインターネット接続を使います。仮想環境をこれから作る場合は[バックエンドの初回の準備](README.md#初回の準備)を参照してください。

```sh
cd backend
python -m pip install -r requirements.txt
python -B demo_matching.py
```

投稿例「PythonでDiscordの通知ボットを作りたい。」には `python`、`Discord`、`Bot開発`、`自動化` のタグが付きます。デモの基準値 `0.87` では次の2人が候補に上がります。

| 部員 | 採用された過去投稿 | 類似度（表示値） | 共通タグ |
| --- | --- | --- | --- |
| ラン | `post_42` | 0.938 | Discord、Bot開発 |
| トワ | `post_78` | 0.873 | 自動化 |

## デモデータの保存と再生

引き続き `backend` で実行します。架空の部員16人、過去投稿17件、新規投稿例1件を使います。最初のコマンドで各投稿のID・投稿者ID・本文・日付・タグ・384次元のベクトルをUTF-8のJSONに保存します。2行目は保存済みの値だけで同じ候補を再現し、3行目は同じ投稿者の新しい本文だけをモデルで分析します。

```sh
python -B demo_matching.py --export demo_snapshot.json
python -B demo_matching.py --load demo_snapshot.json
python -B demo_matching.py --load demo_snapshot.json --text "空いた部室をスマホから予約したい"
```

`--export` は指定したファイルを置き換えます。`demo_snapshot.json` はローカルの検証用で、Gitの除外対象です。Firestoreの項目名と投入先は③との接続時に確認します。

## ③のバックエンドへ渡すもの

- `analyze_post(model, text)` は新規投稿の `tags` と `vector` を返します。
- `find_candidates(new_post, past_posts, threshold)` は本人の投稿を除き、相手ごとに最も似た過去投稿を1件選びます。候補は類似度の降順で、各候補に相手の `user_id`、採用投稿の `post_id`、`similarity`、その投稿との `common_tags` が入ります。共通タグが空でも基準値以上なら候補です。
- ④は基準を満たす全員を③へ渡します。「既存ペアを除いて新規最大5人」は、③が既存ペアを照合する段階で数えます。データの受け渡し例は[③・④の受け渡し案](ai_backend_handoff.md)にあります。

## 辞書の変更と検証

| 変更したいもの | 定義元 |
| --- | --- |
| タグ名・表記ゆれ | `TAG_KEYWORDS` — [matching_logic.py](matching_logic.py) |
| デモ用の部員・投稿 | [demo_data.py](demo_data.py) |
| デモの類似度の基準値 | `DEMO_THRESHOLD` — [demo_matching.py](demo_matching.py) |

次のコマンドは `backend` から実行します。

```sh
python -B -m unittest -v
python -B evaluate_threshold.py
python -B check_demo_candidates.py
```

単体テストはモデルのダウンロードなしで、タグ付け、部員ごとの候補選択、JSONの保存・復元を確認します。リポジトリのルートから実行する場合は `python -B -m unittest discover -s backend -v` を使います。

`evaluate_threshold.py` は人が判定した投稿の組で基準値を比較し、`check_demo_candidates.py` は部室予約など別の投稿で実際の相手と共通タグを表示します。デモ5例では `0.87` で期待した延べ8人を全員拾い、想定外の候補は延べ11人でした。`0.86` では想定外が延べ19人、`0.88` では期待した相手を延べ1人取りこぼしました。
