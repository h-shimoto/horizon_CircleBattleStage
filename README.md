# horizon_CircleBattleStage
ホライズン、Circle Battle Stageに向けたアプリケーションのチーム開発用リポジトリ

## ④のローカルデモ

Python 3.13.3 の仮想環境で、リポジトリのルートから実行します。初回のモデル取得にはインターネット接続が必要です。

```sh
python -m pip install -r requirements.txt
python -B demo_matching.py --export demo_snapshot.json
python -B demo_matching.py --load demo_snapshot.json
python -B demo_matching.py --load demo_snapshot.json --text "空いた部室をスマホから予約したい"
```

- `--export` は架空の部員16人、過去投稿17件、新規投稿例1件をUTF-8のJSONに保存します。各投稿には本文・日付・ID・タグと384個の数値が入ります。同じパスを指定すると再生成した内容で置き換えます。
- `--load` は保存した新規投稿例を再生します。モデルは読み込まず、JSONの数値から候補を計算します。`--text` も指定すると、新しい本文だけを分析します。投稿者は新規投稿例と同じ部員です。
- ローカルデモの基準値は `0.87` です。5つの投稿例では、期待した延べ8人を全員拾い、余分な候補は11人でした。`0.86` では余分な候補が19人、`0.88` では期待した相手の取りこぼしが1人でした。
- JSONはローカルの検証形式です。Firestoreの項目名と投入先は、[③・④の受け渡し案](ai_backend_handoff.md)をもとに確認します。
