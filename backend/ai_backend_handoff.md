# ③バックエンド・④投稿分析の受け渡し

[`POST /posts`](https://github.com/h-shimoto/horizon_CircleBattleStage/blob/60200350301c1875abaab1863aae86c6ddef2689/backend/main.py#L101-L165) では、④の投稿分析と候補抽出の間に、③が Firestore への保存と読み込みを行います。2人が同時に投稿した場合でも、各自の投稿を先に保存しておけば、後から読み込む側は相手の投稿を比較できます。

## 起動から投稿保存、候補抽出まで

FastAPI の `lifespan` で、リクエストの受付前に `load_model()` を呼びます。投稿時にもう一度呼んでも同じプロセスでは準備済みのモデルを再利用します。初回のモデル取得にはインターネット接続が必要です。

| 順番 | 担当と処理 | 受け渡すデータ |
| --- | --- | --- |
| 1 | ④の `analyze_post(load_model(), text)` | 新規投稿の本文を受け取り、`tags`（文字列のリスト）と `vector`（384個の数値のリスト）を含む辞書を返す。ベクトル化の際に④が `query: ` を付ける |
| 2 | ③が `is_valid_vector()` で再確認し、`new_post` を `posts` に保存 | `user_id`、`text`、`tags`、`vector`、`created_at` を保存し、Firestore が発行した投稿IDを控える |
| 3 | ③が保存後に `posts` を読み、`other_posts` を作成 | 本人の投稿と上記5項目のいずれかが欠けた投稿を除外する。各要素はドキュメントIDを使った `post_id` と、保存済みの `user_id`、`tags`、`vector` を持つ辞書 |
| 4 | ④の `find_candidates(new_post, other_posts, threshold=DEMO_THRESHOLD)` | 相手ごとに最も似た投稿を1件選び、基準値以上の候補を類似度順のリストで返す。該当者がいなければ `[]` |
| 5 | ③が `save_candidates(post_ref.id, new_post, candidates)` を呼ぶ | 既存ペアと回答状況を確認して候補を保存する。投稿APIが画面に返すのは新規投稿の `post_id` |

各候補の `user_id` と `post_id` は相手のIDと採用した過去投稿のIDです。`similarity` はコサイン類似度、`common_tags` は採用した投稿と新規投稿の共通タグです。投稿時期に制限はなく、共通タグが空でも基準値以上なら候補に含めます。

基準値は [matching_logic.py](matching_logic.py) の `DEMO_THRESHOLD`（暫定値 `0.8725`）で管理します。③はこの定数を直接使います。④が定数名や `load_model`、`analyze_post`、`find_candidates` の名前・引数・戻り値を変更する場合は、先に③と相談します。

### 不正な投稿の扱い

- **新規投稿**では、④の `embed_text()` が生成直後に384次元の数値配列か、長さが有限でゼロより大きいかを確認します。NaN・無限大・全要素が0のベクトルは `ValueError` になります。③は分析中の `ValueError` を捕捉した場合も、`is_valid_vector()` が失敗した場合も、投稿を保存せず HTTP 500「投稿の分析に失敗しました」を返します。
- **過去投稿**では、④が本人の投稿を再度除き、ID・タグ・ベクトルが不正な投稿だけを飛ばして除外件数を記録します。既存データは削除しません。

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
- `likes` のドキュメントIDは方向別に `自分のID_相手のID` を使います。③は「今回はパス」の返事と、その時点の共通タグごとのパス日時（ペアの `passed_tags`）を同じトランザクションで保存します。

④は基準値以上の全員を類似度順に渡します。③は[候補の保存処理](https://github.com/h-shimoto/horizon_CircleBattleStage/blob/60200350301c1875abaab1863aae86c6ddef2689/backend/candidate_store.py#L26-L191)で、**新規作成と再表示を合わせて1投稿につき最大5人**まで数えます。

| 保存時の状態 | ③の処理 | 5人の上限に含めるか |
| --- | --- | --- |
| ペアがない | 新規作成 | 作成時に1人 |
| メモだけのペア（下記「投稿の削除と候補ペア」） | 新しい共通タグがすべて直近7日間にパスしたタグ（空を含む）なら何もしない。それ以外は新規作成 | 作成時に1人 |
| どちらかがパス | 下記の条件を満たす場合だけ再表示 | 再表示時に1人 |
| 双方が未回答 | 類似度が上がった場合だけ投稿・スコア・共通タグを更新（再表示後は下記の例外あり） | 含めない |
| 片方が「話してみたい」で相手は未回答、または双方が「話してみたい」 | ペアと返事を保持 | 含めない |

たとえば、類似度1位がマッチ済みなら2〜6位の新規5人を保存できます。1位が再表示の対象なら、新規はあと4人です。④のテスト `test_six_eligible_members_reach_pair_check` では、③の判定前に6人全員を順番に返すことを確認します。

### パスした相手を再表示する条件

新しい投稿が基準値を満たしたときに、④が相手ごとに選んだ最も似ている1件の共通タグで判定します。7日経過しただけでは再表示しません。

- 共通タグがある場合、直近7日間にそのペアでパスしていないタグが1つでもあれば再表示します。たとえば `React` だけをパスした翌日でも、`React` と `python` が共通なら再表示します。
- 共通タグが空の場合、最後のパスから7日以上経過していれば再表示します。

再表示時はペアの投稿を入れ替え、両者の返事を削除します。`passed_tags` は残ります。再表示後に双方が未回答の間も、新しい共通タグがすべて直近7日間にパスしたタグ（共通タグが空の場合を含む）なら、類似度が上がっても内容を更新しません。そのため、以前パスした話題には戻りません。

### 候補一覧に出すペア（12/18 追加）

`GET /candidates` は、自分がまだ返事していない相手のうち、**相手が自分をパスしていない**ペアだけを返します。どちらかがパスすると、パスした人とパスされた人のどちらの候補一覧からも消えます。再表示されると両者の返事が消えるので、2人の候補一覧にまた出ます。相手がもうパスしているペアへの返事（`POST /likes`）は 404 です（古い画面から押されたときのため）。2人の投稿（`post_id`・`text`・`created_at`）のどれかが欠けたペアも返しません。

### 投稿の削除と候補ペア（12/18 追加）

③の `DELETE /posts/{post_id}?user_id=` で本人が投稿を削除すると、③はまず投稿に削除中の印（`deleting: true`）をつけ、その投稿を使っているペアを1組ずつトランザクションで片付けてから、最後に投稿を消します。途中で失敗しても投稿は残るので、もう一度削除すればやり直せます。削除中の投稿は、③が `find_candidates` に渡す `other_posts` に入れません。

| 削除時のペアの状態 | ③の処理 |
| --- | --- |
| 双方が未回答、または片方だけ「話してみたい」で、`passed_tags` がない | ペアと返事を削除 |
| 同じ状態で `passed_tags` がある（再表示後のペアなど） | 返事を削除し、`user_ids` と `passed_tags` だけの「メモだけのペア」にする。候補一覧に出さず、返事は 404 |
| どちらかがパス | ペアと返事を保持（候補一覧には出ない） |
| 双方が「話してみたい」 | ペアと返事を保持（マッチ一覧は変わらない） |

削除した投稿の代わりに、同じ人のほかの投稿でペアを作り直すことはしません。次にどちらかが投稿して基準値を満たせば、上の表のとおり保存されます。

## ③が受け取る初期データ

④が生成した [backend/seed_data.json](seed_data.json) を使います。③がFirestoreへの書き込み、候補作成、初期状態へのリセットを担当します。データを更新する際は④の[初期データの出力手順](README_04_matching.md#③に渡す初期データを作る)を参照してください。

| JSONのキー | 形 | Firestoreでの扱い |
| --- | --- | --- |
| `users` | `u01`〜`u30` がダミー部員、`u31`〜`u60` が体験用ゲスト。全員が `name`、整数の `grade`、架空のDiscordユーザー名 `contact` を持つ | キーをそのまま部員のドキュメントIDに使う |
| `posts` | ダミー部員30人が各5件投稿した合計150件の配列。各投稿は `user_id`、`text`、`tags`、384要素の `vector`、`created_at` を持つ | 投稿IDを自動発行し、保存後のIDを使って③が候補を作る |

`created_at` は時差付きのISO 8601文字列です。日付だけの原稿に日本時間の正午を補い、例えば `2026-10-05T12:00:00+09:00` としています。③の取り込み処理では、Firestoreへの保存前にタイムゾーン付きの日時型に戻します。

```python
import json
from datetime import datetime
from pathlib import Path

# backendフォルダーを作業ディレクトリにして、同梱のJSONを読み込む。
data = json.loads(Path("seed_data.json").read_text(encoding="utf-8"))
for post in data["posts"]:
    post["created_at"] = datetime.fromisoformat(post["created_at"])
print(len(data["users"]), len(data["posts"]))  # 60 150
```

ゲストは通常の部員と同じ形式です。初期投稿・初期候補・返事はありません。[3台の担当と体験用の投稿例](README_04_matching.md#3台のpcで体験者を交代する)を参照してください。ソラの新規投稿例は実演用に分け、ローカル再生用の `demo_snapshot.json` は従来の規模（16人・過去投稿17件・新規投稿1件）を維持しています。

### 初期データの投入とリセット

**③の [`seed.py`](https://github.com/h-shimoto/horizon_CircleBattleStage/blob/60200350301c1875abaab1863aae86c6ddef2689/backend/seed.py) は、接続先の `likes`、`candidates`、`posts`、`users` の全ドキュメントを削除して入れ直します。** 実行前にデモ用の接続先と、データを消してよいタイミングをチームで確認してください。

1. ③が `seed.py` を含む環境で、`backend` から `python seed.py` を実行します。`yes` 以外を入力すると何も変更せず終了します。
2. `yes` を入力すると、削除前に部員と投稿の必須項目、ベクトル、タイムゾーン付きの日時などを検証し、投稿を古い順に並べます。読み込みや検証に失敗した場合は削除しません。
3. 削除後、部員と投稿を登録し、保存済みベクトルを使って候補を作り直します。今回のJSONと基準値 `0.8725` で③の処理を模擬DBで確認した結果は、部員60人、投稿150件、候補365組、返事0件です。新規5人の上限は投稿ごとに適用されます。
4. 3台で共有するため、実行するのは合意した担当者1人です。全員が操作を止め、完了後に再読み込みして未使用ゲストを選択します。途中で失敗すると一部だけ登録された状態になるため、最後の件数を確認してください。

初期投入では投稿ごとに候補を調べ、ペアごとにトランザクションを実行します。今回は模擬DBで1,427回だったため、開始前に時間の余裕をもって投入し、交代時はゲストを切り替えてください。

③の `backend/seed.py` はJSONの件数に応じて処理するため、ロジック変更は不要です。冒頭の説明に旧件数（16人・17件）が残っているので、次回の更新時に「seed_data.json の部員と投稿」とするとデータ変更時の混乱を防げます。
