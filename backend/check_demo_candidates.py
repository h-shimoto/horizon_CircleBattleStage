"""同じ過去投稿に対し、基準値変更の前後で期待した相手が残るかを確認する。"""

from demo_data import MEMBERS, NEW_POST, PAST_POSTS
from matching_logic import DEMO_THRESHOLD, analyze_post, find_candidates, load_model


# 以前のデモ5例と追加の8例で、期待する相手を取りこぼさない基準値を探す。
CASES = [
    (NEW_POST["text"], {"u02", "u04"}),
    ("部の部屋を使う人が重ならないよう、スマホから空き時間を予約できるようにしたい。",
     {"u05", "u06"}),
    ("展示用にいつもの部屋を3Dで再現したいです。机の形をBlenderで作れる方いませんか。",
     {"u02", "u11"}),
    ("合宿の精算が毎回大変。買い出しの領収書を撮ったら自動で支出一覧に載せたい。",
     {"u13", "u14"}),
    ("草木染めに興味があります。玉ねぎの皮を煮出して布を染める実験をしませんか。",
     set()),
    ("学園祭で来場者が集中する時間を、過去の入場記録から集計してグラフで見たい。", {"u07", "u08"}),
    ("新入生向けの入部ページをスマホで操作しやすくしたい。ボタンの位置や文字サイズを改善しませんか。", {"u09", "u10"}),
    ("初心者同士でギターのコードを放課後に練習したいです。", {"u03", "u12"}),
    ("アニメ作品に使う効果音を自分で録音して編集したい。", {"u15"}),
    ("備品の貸し出し管理をしたい。QRコードで誰がケーブルを返却したか記録したい。", {"u16"}),
    ("星空を撮影するために望遠鏡の使い方を学びたい。", set()),
    ("Pythonで機械学習を勉強して、手書き文字の認識に挑戦したい。", set()),
    ("ReactとTypeScriptで将棋の対局アプリを作ってみたい。", set()),
]


# 基準値の選定には使わない別の投稿。期待する相手は本文を読んで事前に指定する。
VALIDATION_CASES = [
    ("サークルの経費を管理したい。領収書から金額を読み取って自動で会計を記録したい。", {"u13", "u14"}),
    ("部室の二重予約を防ぐために空き枠を確認できる予定表を作りたいです。", {"u05", "u06"}),
    ("部室をBlenderでモデリングして3Dの展示作品にしたい。", {"u02", "u11"}),
    ("文化祭の来場者数を分析して何時に混んだか可視化したい。", {"u07", "u08"}),
    ("自作の曲をギターで弾けるように一緒に練習したいです。", {"u03", "u12"}),
    ("部室で将棋の定跡を覚えて大会に出たい。", set()),
    ("Discordで英語だけで雑談する会に参加したい。", set()),
    ("ハッカソンで迷子の猫を探す地図アプリを作りたい。", set()),
]


def compare_thresholds(cases, model, past_posts):
    """本文の分析と部員ごとの順位付けは一度だけ行い、基準値ごとの人数を集計する。"""
    thresholds = sorted({0.87, DEMO_THRESHOLD, 0.88})
    missed = dict.fromkeys(thresholds, 0)
    extra = dict.fromkeys(thresholds, 0)
    for text, expected in cases:
        new_post = {"user_id": NEW_POST["user_id"], **analyze_post(model, text)}
        ranked = find_candidates(new_post, past_posts, min(thresholds))
        print(f"\n投稿: {text}")
        for threshold in thresholds:
            # 類似度は丸めずに判定し、③が既存ペアを照合する前の全候補を比べる。
            candidates = [c for c in ranked if c["similarity"] >= threshold]
            actual = {c["user_id"] for c in candidates}
            missed[threshold] += len(expected - actual)
            extra[threshold] += len(actual - expected)
            if threshold == DEMO_THRESHOLD:
                for candidate in candidates:
                    member = MEMBERS[candidate["user_id"]]["name"]
                    print(f"  {member} {candidate['post_id']} {candidate['similarity']:.4f}"
                          f" / 共通タグ {candidate['common_tags']}")
                print("取りこぼし:", sorted(expected - actual))
                print("余分な候補:", sorted(actual - expected))

    print(f"\n{len(cases)}例 / 期待する相手は延べ{sum(len(ids) for _, ids in cases)}人")
    print("基準値  取りこぼし  余分な候補")
    for threshold in thresholds:
        print(f"{threshold:.4f}      {missed[threshold]}          {extra[threshold]}")


if __name__ == "__main__":
    # 過去投稿を一度だけ分析し、どのケースでも同じ候補集合を使う。
    model = load_model()
    past_posts = [
        {**post, **analyze_post(model, post["text"])} for post in PAST_POSTS
    ]
    print("基準値の選定用")
    compare_thresholds(CASES, model, past_posts)
    print("\n選定に使わなかった投稿での確認")
    compare_thresholds(VALIDATION_CASES, model, past_posts)
