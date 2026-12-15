"""デモ用のデータを Firestore に入れ直すスクリプト（結合-B）。

やること
  1. users・posts・candidates・likes の中身を全部消す
  2. seed_data.json の部員（16人）と投稿（17件）を入れる
  3. 投稿を古い順に1件ずつ入れながら、本番の POST /posts と同じやり方で候補ペアを作る

使い方（backend フォルダで）
  python seed.py
  → 「yes」と打ったときだけ実行する。ほかの文字なら何もしないで終わる。
  → 消す前に seed_data.json の中身を確かめる。おかしければ何も消さずに止まる。

注意
  Firestore のデータが全部消えるので、実行する前に必ずチームに確認すること。
"""

import json
import math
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


def is_text(value) -> bool:
    """空でない文字なら True"""
    return isinstance(value, str) and value.strip() != ""


def is_number(value) -> bool:
    """普通の数（True/False・NaN・無限大は除く）なら True"""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def find_problems(data) -> list[str]:
    """seed_data.json の中身を確かめて、おかしいところを文章のリストで返す（なければ空のリスト）。

    全部消す前に呼ぶ。途中でエラーになって「消したのに入れ直せない」状態にならないようにするため
    （PR #17 のレビューで足した）。
    """
    problems = []
    if not isinstance(data, dict):
        return ["ファイル全体が { } の形になっていない"]
    users = data.get("users")
    posts = data.get("posts")
    if not isinstance(users, dict) or not users:
        problems.append("users がない、または空")
        users = {}
    if not isinstance(posts, list) or not posts:
        problems.append("posts がない、または空")
        posts = []

    # 部員：IDに「/」は使えない（Firestore の決まり）。名前・連絡先は文字、学年は整数
    for user_id, user in users.items():
        if not is_text(user_id) or "/" in user_id:
            problems.append(f"users の ID「{user_id}」が使えない")
        if not isinstance(user, dict):
            problems.append(f"users[{user_id}] が {{ }} の形になっていない")
            continue
        if not is_text(user.get("name")):
            problems.append(f"users[{user_id}] の name がない、または空")
        grade = user.get("grade")
        if not isinstance(grade, int) or isinstance(grade, bool):
            problems.append(f"users[{user_id}] の grade が整数でない")
        if not is_text(user.get("contact")):
            problems.append(f"users[{user_id}] の contact がない、または空")

    # 投稿：user_id は部員の中にいる。本文は空でない。tags は文字のリスト。
    #       vector は384個の普通の数で、全部0ではない。created_at は日時として読める
    for i, post in enumerate(posts, start=1):
        where = f"posts の {i}件目"
        if not isinstance(post, dict):
            problems.append(f"{where} が {{ }} の形になっていない")
            continue
        if post.get("user_id") not in users:
            problems.append(f"{where} の user_id「{post.get('user_id')}」が users にいない")
        if not is_text(post.get("text")):
            problems.append(f"{where} の text がない、または空")
        tags = post.get("tags")
        if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
            problems.append(f"{where} の tags が文字のリストでない")
        vector = post.get("vector")
        if not isinstance(vector, list) or len(vector) != 384:
            problems.append(f"{where} の vector が384個の数でない")
        elif not all(is_number(x) for x in vector) or not any(x != 0 for x in vector):
            problems.append(f"{where} の vector に数でない値があるか、全部0")
        try:
            created_at = datetime.fromisoformat(post.get("created_at"))
        except (TypeError, ValueError):
            problems.append(f"{where} の created_at が日時として読めない")
        else:
            # タイムゾーン（+09:00 など）がない日時は、日本時間か世界標準時か分からない。
            # また、ある日時とない日時は比べられず、並べ替えでエラーになる（12/16 PR #17 のレビュー）
            if created_at.tzinfo is None:
                problems.append(f"{where} の created_at にタイムゾーン（+09:00 など）がない")
    return problems


def load_seed() -> tuple[dict, list[dict]]:
    """seed_data.json を読んで中身を確かめ、(部員の辞書, 投稿のリスト) を返す。

    中身がおかしければ ValueError を出す（このときはまだ何も消していない）。
    投稿の created_at は文字列（例 "2026-10-05T12:00:00+09:00"）なので、
    Firestore に日時型で入るように datetime に直す。
    """
    with open(SEED_FILE, encoding="utf-8") as f:
        data = json.load(f)

    problems = find_problems(data)
    if problems:
        raise ValueError("\n".join(problems))

    users = data["users"]   # {"u01": {"name", "grade", "contact"}, ...}
    posts = []
    for post in data["posts"]:
        post = dict(post)   # 元のデータを書き換えないように写しを作る
        post["created_at"] = datetime.fromisoformat(post["created_at"])
        posts.append(post)

    # 古い順に並べ替える（本番で投稿が届く順番を、まねするため）。
    # 全部消す前にここで済ませておき、万一並べ替えでエラーになっても、何も消さずに止まるようにする
    try:
        posts.sort(key=lambda p: p["created_at"])
    except TypeError as e:
        raise ValueError(f"投稿を日時の順に並べ替えられない（{e}）")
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

    # 2. 投稿：古い順に入れる（並べ替えは load_seed で、消す前に済ませてある）
    saved_posts = []   # ここまでに入れた投稿（④に渡す形）
    for post in posts:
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
        # 先に読んで中身を確かめる。おかしければ、何も消さずにここで止まる
        try:
            users, posts = load_seed()
        except (OSError, json.JSONDecodeError, ValueError) as e:
            print("seed_data.json に問題があるので、やめました（Firestore は何も変えていません）")
            print(e)
            raise SystemExit(1)
        delete_all()
        insert_seed(users, posts)
        print("--- 入れ直したあとの件数 ---")
        show_counts()
