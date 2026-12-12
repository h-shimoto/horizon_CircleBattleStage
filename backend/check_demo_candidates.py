"""基準値の選定に使わなかった投稿を、既存のデモ部員に照らして確認する。"""

from demo_data import MEMBERS, NEW_POST, PAST_POSTS
from matching_logic import analyze_and_match, analyze_post, load_model


# ソラが次の投稿をしたと仮定する。期待する相手は投稿の目的を読んで先に決めた。
# 順に、部室予約、立体制作、会計入力、既存データに仲間がいないテーマを試す。
CASES = [
    ("部の部屋を使う人が重ならないよう、スマホから空き時間を予約できるようにしたい。",
     {"u05", "u06"}),
    ("展示用にいつもの部屋を3Dで再現したいです。机の形をBlenderで作れる方いませんか。",
     {"u02", "u11"}),
    ("合宿の精算が毎回大変。買い出しの領収書を撮ったら自動で支出一覧に載せたい。",
     {"u13", "u14"}),
    ("草木染めに興味があります。玉ねぎの皮を煮出して布を染める実験をしませんか。",
     set()),
]


if __name__ == "__main__":
    # 過去投稿を一度だけ分析し、どのケースでも同じ候補集合を使う。
    model = load_model()
    past_posts = [
        {**post, **analyze_post(model, post["text"])} for post in PAST_POSTS
    ]
    for text, expected in CASES:
        # ③が利用する関数で、ソラの投稿に対する候補を確認する。
        candidates = analyze_and_match(NEW_POST["user_id"], text, past_posts)["candidates"]
        actual = {candidate["user_id"] for candidate in candidates}

        # 候補の順位と採用投稿を見たうえで、期待との差を部員単位で確認する。
        print(f"\n投稿: {text}")
        for candidate in candidates:
            member = MEMBERS[candidate["user_id"]]["name"]
            # 実際に採用された過去投稿と新規投稿の両方に付いたタグを表示する。
            print(f"  {member} {candidate['post_id']} {candidate['similarity']:.4f}"
                  f" / 共通タグ {candidate['common_tags']}")
        print("取りこぼし:", sorted(expected - actual))
        print("余分な候補:", sorted(actual - expected))
