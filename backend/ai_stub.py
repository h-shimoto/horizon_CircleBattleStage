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
      candidates : 候補のリスト（F4-2・F4-3で使う。今は空）
    """
    return {
        "tags": ["仮タグ"],
        "vector": [random.random() for _ in range(384)],
        "candidates": [],
    }