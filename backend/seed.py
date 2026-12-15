"""デモ用のデータを Firestore に入れ直すスクリプト（結合-B）。

やること
  1. users・posts・candidates・likes の中身を全部消す
  2. seed_data.json の部員（16人）と投稿（17件）を入れる
  3. 投稿を古い順に1件ずつ入れながら、本番の POST /posts と同じやり方で候補ペアを作る

使い方（backend フォルダで）
  python seed.py
  → 「yes」と打ったときだけ実行する。ほかの文字なら何もしないで終わる。

注意
  Firestore のデータが全部消えるので、実行する前に必ずチームに確認すること。
"""

import json
from datetime import datetime
from pathlib import Path

from candidate_store import save_candidates
from db import db
from matching_logic import DEMO_THRESHOLD, find_candidates

# seed_data.json は、このファイルと同じフォルダにある
SEED_FILE = Path(__file__).parent / "seed_data.json"

# 消すコレクション。返事 → 候補 → 投稿 → 部員 の順に消す
COLLECTIONS = ["likes", "candidates", "posts", "users"]


def delete_all() -> None:
    """COLLECTIONS の中のドキュメントを全部消す"""
    for name in COLLECTIONS:
        count = 0
        for doc in db.collection(name).stream():
            doc.reference.delete()
            count += 1
        print(f"{name}: {count}件 消しました")


def load_seed() -> tuple[dict, list[dict]]:
    """seed_data.json を読み、(部員の辞書, 投稿のリスト) を返す。

    投稿の created_at は文字列（例 "2026-10-05T12:00:00+09:00"）なので、
    Firestore に日時型で入るように datetime に直す。
    """
    with open(SEED_FILE, encoding="utf-8") as f:
        data = json.load(f)

    users = data["users"]   # {"u01": {"name", "grade", "contact"}, ...}
    posts = []
    for post in data["posts"]:
        post = dict(post)   # 元のデータを書き換えないように写しを作る
        post["created_at"] = datetime.fromisoformat(post["created_at"])
        posts.append(post)
    return users, posts


def insert_seed(users: dict, posts: list[dict]) -> None:
    """部員と投稿を入れ、投稿ごとに候補ペアを作る"""
    # 1. 部員：ドキュメントIDを u01 などに決めて入れる
    for user_id, user in users.items():
        db.collection("users").document(user_id).set({
            "name": user["name"],
            "grade": user["grade"],
            "contact": user["contact"],
        })
    print(f"users: {len(users)}件 入れました")

    # 2. 投稿：古い順に入れる（本番で投稿が届く順番を、まねするため）
    saved_posts = []   # ここまでに入れた投稿（④に渡す形）
    for post in sorted(posts, key=lambda p: p["created_at"]):
        new_post = {
            "user_id": post["user_id"],
            "text": post["text"],
            "tags": post["tags"],
            "vector": post["vector"],
            "created_at": post["created_at"],
        }
        _, post_ref = db.collection("posts").add(new_post)

        # 3. 本番の POST /posts と同じく、本人以外の投稿から候補を探して保存する
        other_posts = [p for p in saved_posts if p["user_id"] != new_post["user_id"]]
        candidates = find_candidates(new_post, other_posts, threshold=DEMO_THRESHOLD)
        log = save_candidates(post_ref.id, new_post, candidates)
        print(f"投稿 {new_post['user_id']}（{post_ref.id}）: 候補 {len(candidates)}人")
        for line in log:
            print(f"  {line}")

        saved_posts.append({
            "post_id": post_ref.id,
            "user_id": new_post["user_id"],
            "tags": new_post["tags"],
            "vector": new_post["vector"],
        })
    print(f"posts: {len(saved_posts)}件 入れました")


def show_counts() -> None:
    """入れ終わったあとの件数を表示する（確認用）"""
    for name in ["users", "posts", "candidates", "likes"]:
        count = sum(1 for _ in db.collection(name).stream())
        print(f"{name}: {count}件")


if __name__ == "__main__":
    print("Firestore の users・posts・candidates・likes を全部消して、デモ用のデータを入れ直します。")
    answer = input("本当に実行するなら yes と打ってください: ")
    if answer.strip() != "yes":
        print("やめました（何も変えていません）")
    else:
        users, posts = load_seed()   # 先に読んでおく（ファイルが壊れていたら、消す前に止まる）
        delete_all()
        insert_seed(users, posts)
        print("--- 入れ直したあとの件数 ---")
        show_counts()
