# ④ 投稿のタグ付けとマッチング

部員が「やってみたいこと」を投稿したときに、他の部員の過去投稿から興味の近い相手を探します。タグは候補カードで共通点を説明するために使い、候補の順位は本文のコサイン類似度で決めます。

## ローカルで試す

Python 3.13.3 の仮想環境を有効にして、リポジトリのルートから実行します。初回は文章モデル `intfloat/multilingual-e5-small` のダウンロードにインターネット接続を使います。仮想環境をこれから作る場合は[バックエンドの初回の準備](README.md#初回の準備)を参照してください。

```sh
cd backend
python -m pip install -r requirements.txt
python -B demo_matching.py
```

投稿例「PythonでDiscordの通知ボットを作りたい。」には `python`、`Discord`、`Bot開発`、`自動化` のタグが付きます。デモの暫定基準値 `0.8725` では次の2人が候補に上がります。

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

## ③の投稿APIとローカルデモの違い

[PR #14 の投稿API](https://github.com/h-shimoto/horizon_CircleBattleStage/pull/14) は、FastAPI の起動時に `load_model()` でモデルを準備します。2人が同時に投稿しても互いの投稿を見落としにくくするため、**自分の投稿を保存してから他の人の投稿を読みます**。

1. ④の `analyze_post(load_model(), text)` で新しい本文のタグと384次元のベクトルを取得します。
2. ③が分析結果を本文と一緒に Firestore に保存し、他の部員の過去投稿を読みます。
3. ④の `find_candidates(new_post, other_posts, threshold=DEMO_THRESHOLD)` で、基準値以上の候補を部員ごとに1件ずつ、類似度順で取得します。共通タグが空の人も対象です。
4. ③が既存ペアを確認し、今回の投稿で新たに作るペアを最大5人分に絞ります。

ローカルデモの `--load ... --text ...` では、分析と候補抽出をまとめて行う `analyze_and_match()` を使います。Firestore には接続しません。引数・戻り値の例と初期データの読み込み方は[③・④の受け渡し](ai_backend_handoff.md)を参照してください。

## 辞書の変更と検証

辞書は40種類です。タグの照合時だけ全角・半角と英字の大小をそろえます。たとえば「ＴＳ」と「TypeScript」は同じタグになり、「JavaScript」に「Java」は付きません。既存のタグ名を変えると保存済みのタグと一致しなくなるため、表記ゆれはキーワードの一覧に加えます。初期データと辞書の一致は単体テストで確認できます。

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

`evaluate_threshold.py` は全153組の類似度を計算し、正解を決めた12組を評価します。`check_demo_candidates.py` はソラの投稿ごとに、部員単位で候補と共通タグを確認します。次の表は③がペアを照合する前の延べ人数です。

| 基準値 | 選定用13例での取りこぼし / 想定外 | 別の8例での取りこぼし / 想定外 |
| --- | --- | --- |
| 0.87 | 0 / 18 | 0 / 10 |
| 0.8725 | 0 / 13 | 0 / 10 |
| 0.88 | 1 / 6 | 0 / 4 |

選定用13例の期待候補は延べ16人です。最も低い類似度は通知ボットとチャットでの自動通知の約0.87307で、少し余裕を残して0.8725を採用しました。選定に使わなかった8例でも期待した延べ10人を全員拾えましたが、想定外の人数は変わりませんでした。たとえば「Discordで英語の雑談」と「Discordの通知ボット」が候補になります。実際の部員の投稿でも再評価が必要です。

## ④の作業ルール

- ③が直接使う `load_model`、`analyze_post`、`find_candidates`、`DEMO_THRESHOLD` の名前や関数の引数・戻り値を変更する場合は、事前に③と相談します。
- 編集対象は④の担当ファイルに限定します。マージで取り込んだファイルを含め、他の担当者のファイルや担当が不明なファイルを変更する場合は、事前に依頼者の許可を取ります。
- 他の担当者に変更をお願いしたい場合は、対象ファイル、変更内容、理由を④の引き継ぎ文書と作業報告に明記します。
