from db import db

MAX_NEW_PAIRS = 5   # 1回の投稿で新しく作る候補ペアの上限（要件F4。人数は調整可）


def make_pair_id(user_a: str, user_b: str) -> str:
    """2人のIDを並べ替えてつなぐ。A→B と B→A が同じIDになる"""
    first, second = sorted([user_a, user_b])
    return f"{first}_{second}"


def has_answered(user_a: str, user_b: str) -> bool:
    """どちらかがもう返事（話してみたい・パス）をしていれば True"""
    likes = db.collection("likes")
    return (
        likes.document(f"{user_a}_{user_b}").get().exists
        or likes.document(f"{user_b}_{user_a}").get().exists
    )


def save_candidates(new_post_id: str, new_post: dict, candidates: list[dict]) -> list[str]:
    """④から届いた候補を candidates に保存する（F4-3・F4-2）。

    渡すもの
      new_post_id : 今回保存した投稿のID
      new_post    : 今回保存した投稿（user_id・text・created_at を使う）
      candidates  : ④から届いた候補のリスト（類似度の高い順）。
                    1件は {"user_id", "post_id", "similarity", "common_tags"}
    返すもの
      候補ごとに何をしたかの記録（確認用）
    """
    me = new_post["user_id"]
    created = 0          # 今回新しく作ったペアの数
    log = []

    for cand in candidates:                      # 類似度の高い順に1件ずつ
        other = cand["user_id"]
        pair_id = make_pair_id(me, other)
        pair_ref = db.collection("candidates").document(pair_id)
        pair_doc = pair_ref.get()

        # 1. 保存しない場合を先に除く
        if pair_doc.exists:
            if has_answered(me, other):
                log.append(f"{pair_id}: そのまま（返事済み）")
                continue
            if cand["similarity"] <= pair_doc.to_dict()["similarity"]:
                log.append(f"{pair_id}: そのまま（似ている度合いが上がっていない）")
                continue
        elif created >= MAX_NEW_PAIRS:
            log.append(f"{pair_id}: 作らない（新規が上限の{MAX_NEW_PAIRS}人に達した）")
            continue

        # 2. 相手の投稿の本文と投稿日を posts から取ってくる
        other_post = db.collection("posts").document(cand["post_id"]).get()
        if not other_post.exists:
            log.append(f"{pair_id}: 作らない（相手の投稿 {cand['post_id']} が見つからない）")
            continue
        other_data = other_post.to_dict()

        # 3. 保存する（新規でも更新でも、同じ形で丸ごと書く）
        pair_ref.set({
            "user_ids": sorted([me, other]),
            "similarity": float(cand["similarity"]),
            "common_tags": cand["common_tags"],
            "posts": {
                me: {
                    "post_id": new_post_id,
                    "text": new_post["text"],
                    "created_at": new_post["created_at"],
                },
                other: {
                    "post_id": cand["post_id"],
                    "text": other_data["text"],
                    "created_at": other_data["created_at"],
                },
            },
        })

        if pair_doc.exists:
            log.append(f"{pair_id}: 更新（より似ている投稿に変えた）")
        else:
            created += 1
            log.append(f"{pair_id}: 新規作成（{created}人目）")

    return log
