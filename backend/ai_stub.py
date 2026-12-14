import random


def analyze_and_match(new_user_id: str, new_text: str, other_posts: list[dict]) -> dict:
    """④（橋本さん）の処理の代わりになる仮の関数。

    渡すもの
      new_user_id : 新しい投稿の投稿者ID
      new_text    : 新しい投稿の本文
      other_posts : 他の人の過去の投稿のリスト。
                    1件は {"post_id", "user_id", "tags", "vector"}
    返ってくるもの
      tags       : 新しい投稿のタグのリスト
      vector     : 新しい投稿のベクトル（384個の数値）
      candidates : 候補のリスト（F4-2・F4-3で使う。今はでたらめな値）
    """
    # 人ごとに投稿を1件選ぶ（本物は一番似ている投稿を選ぶ。仮なので最後に見た投稿）
    post_of = {}
    for post in other_posts:
        post_of[post["user_id"]] = post["post_id"]

    candidates = []
    for user_id, post_id in post_of.items():
        candidates.append({
            "user_id": user_id,
            "post_id": post_id,
            "similarity": round(random.uniform(0.87, 0.99), 4),   # 基準値0.87以上のでたらめな値
            "common_tags": ["仮タグ"],
        })
    candidates.sort(key=lambda c: c["similarity"], reverse=True)   # 本物と同じく、似ている順

    return {
        "tags": ["仮タグ"],
        "vector": [random.random() for _ in range(384)],
        "candidates": candidates,
    }