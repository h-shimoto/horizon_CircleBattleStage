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

## ③に渡す初期データを作る

[seed_data.json](seed_data.json) に初期データを同梱しています。③はそのまま取り込みに使えます。④がデモの原稿や分析処理を更新したときは、仮想環境を有効にし、`backend` フォルダーで再生成します。

```sh
python -B demo_matching.py --export-seed seed_data.json
```

書き出しに成功すると `backend/seed_data.json` が置き換わり、保存先の絶対パスがターミナルに表示されます。

③に渡すのはこの1ファイルです。部員16人の `users` と、タグ・ベクトル付き過去投稿17件の `posts` が入ります。新規投稿例は実演時に使います。Firestoreでの投稿IDの発行と候補の作成は③が担当します。

## ローカルデモの保存と再生

引き続き `backend` で実行します。架空の部員16人、過去投稿17件、新規投稿例1件を使います。最初のコマンドで各投稿のID・投稿者ID・本文・日付・タグ・384次元のベクトルをUTF-8のJSONに保存します。2行目は保存済みの値だけで同じ候補を再現し、3行目は同じ投稿者の新しい本文だけをモデルで分析します。

```sh
python -B demo_matching.py --export demo_snapshot.json
python -B demo_matching.py --load demo_snapshot.json
python -B demo_matching.py --load demo_snapshot.json --text "空いた部室をスマホから予約したい"
```

`--export` は指定したファイルを置き換えます。`demo_snapshot.json` はローカルの検証用で、Gitの除外対象です。以前の `year`・`posted_at` 形式のJSONもそのまま再生できます。新しい部員IDと連絡先で試すときは再度書き出してください。

## ③のバックエンドへ渡すもの

- `analyze_and_match(new_user_id, new_text, other_posts)` は新規投稿の `tags`、384要素の `vector`、候補一覧 `candidates` を返します。`--text` でもこの関数を使います。
- 内部で `analyze_post` が新しい本文だけを分析します。`find_candidates` が本人の投稿を除き、相手ごとに最も似た過去投稿を1件選びます。共通タグが空でも基準値以上なら候補です。
- ④は基準を満たす全員を類似度順に渡し、③が既存ペアを除いて新規最大5人を数えます。返却例と `seed_data.json` の読み込み方は[③・④の受け渡し](ai_backend_handoff.md)を参照してください。

## 辞書の変更と検証

| 変更したいもの | 定義元 |
| --- | --- |
| タグ名・表記ゆれ | `TAG_KEYWORDS` — [matching_logic.py](matching_logic.py) |
| デモ用の部員・投稿 | [demo_data.py](demo_data.py) |
| デモと③の呼び出しで使う暫定基準値 | `DEMO_THRESHOLD` — [matching_logic.py](matching_logic.py) |

次のコマンドは `backend` から実行します。

```sh
python -B -m unittest -v
python -B evaluate_threshold.py
python -B check_demo_candidates.py
```

単体テストではモデルを模擬して、事前読み込みと初回分析時の読み込み、モデルの再利用、③への返却形式、タグ付け、候補選択、投入用データ、旧版を含むJSONの再生を確認します。リポジトリのルートから実行する場合は `python -B -m unittest discover -s backend -v` を使います。

`evaluate_threshold.py` は人が判定した投稿の組で基準値を比較し、`check_demo_candidates.py` は部室予約など別の投稿で実際の相手と共通タグを表示します。デモ5例では `0.87` で期待した延べ8人を全員拾い、想定外の候補は延べ11人でした。`0.86` では想定外が延べ19人、`0.88` では期待した相手を延べ1人取りこぼしました。

## ④の作業ルール

- 編集対象は④の担当ファイルに限定します。マージで取り込んだファイルを含め、他の担当者のファイルや担当が不明なファイルを変更する場合は、事前に依頼者の許可を取ります。
- 他の担当者に変更をお願いしたい場合は、対象ファイル、変更内容、理由を④の引き継ぎ文書と作業報告に明記します。
