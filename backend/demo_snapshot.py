"""部員と分析済みのデモ投稿を、UTF-8のJSONファイルに保存・復元する。"""

import json
import math
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from demo_data import MEMBERS, NEW_POST, PAST_POSTS
from matching_logic import analyze_post


def prepare_seed_data(model) -> dict:
    """③がFirestoreに渡せる部員と過去投稿をメモリ上に用意する。新規投稿例は実演用に残す。"""
    posts = []
    for post in PAST_POSTS:
        # Firestoreで自動IDを発行するため、ローカルの投稿IDは保存項目から外す。
        posts.append({
            "user_id": post["user_id"],
            "text": post["text"],
            "created_at": datetime.fromisoformat(post["created_at"]),
            **analyze_post(model, post["text"]),
        })
    # 呼び出し元が投入用データを加工しても、元のデモ部員を変更しない。
    users = {user_id: member.copy() for user_id, member in MEMBERS.items()}
    return {"users": users, "posts": posts}


def prepare_snapshot(model) -> dict:
    """新規・過去の両方を通常の分析処理に通し、デモでの役割を区別して保存する。"""
    return {
        "members": MEMBERS,
        "past_posts": [{**p, **analyze_post(model, p["text"])} for p in PAST_POSTS],
        "new_post": {**NEW_POST, **analyze_post(model, NEW_POST["text"])},
    }


def validate_snapshot(data: dict) -> None:
    """参照先の部員、投稿IDの一意性、候補抽出に必要なデータの型を確認する。"""
    if not isinstance(data, dict):
        raise ValueError("JSONの先頭には部員と投稿を含むオブジェクトが必要です")
    members = data.get("members")
    if not isinstance(members, dict) or not isinstance(data.get("past_posts"), list):
        raise ValueError("membersには部員の辞書、past_postsには投稿の配列が必要です")

    for user_id, member in members.items():
        if (not isinstance(user_id, str) or not user_id or not isinstance(member, dict)
                or not isinstance(member.get("name"), str)
                or type(member.get("grade", member.get("year"))) is not int):
            raise ValueError("部員には文字列のID・表示名と整数の学年が必要です")
        # 旧形式の year で保存された部員は、連絡先がなくても再生できる。
        if "grade" in member and (not isinstance(member.get("contact"), str) or not member["contact"]):
            raise ValueError("部員には架空のDiscordユーザー名が必要です")

    seen_ids = set()
    for post in [*data["past_posts"], data.get("new_post")]:
        if not isinstance(post, dict) or not all(
            isinstance(post.get(key), str) and post[key]
            for key in ("post_id", "user_id", "text")
        ):
            raise ValueError("投稿にはID・投稿者ID・本文が必要です")
        # 以前に書き出したデモでは投稿日時のキーが posted_at だった。
        created_at = post.get("created_at", post.get("posted_at"))
        if not isinstance(created_at, str) or not created_at:
            raise ValueError("投稿には投稿日時が必要です")
        post_id = post["post_id"]
        if post_id in seen_ids or post["user_id"] not in members:
            raise ValueError(f"{post_id}: 投稿IDが重複しているか、投稿者が存在しません")
        seen_ids.add(post_id)

        # すべての投稿を検証する。普段は自己投稿として比較から外れるデータも対象にする。
        tags = post.get("tags")
        if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
            raise ValueError(f"{post_id}: tagsには文字列の配列が必要です")
        vector = post.get("vector")
        if (not isinstance(vector, list) or len(vector) != 384
                or not all(type(x) in (int, float) and math.isfinite(x) for x in vector)
                or not any(vector)):
            raise ValueError(f"{post_id}: vectorには384次元の有限な非ゼロベクトルが必要です")


def save_snapshot(path: Path, data: dict) -> None:
    """書き込みが完了した一時ファイルで保存先を置き換える。"""
    validate_snapshot(data)
    with TemporaryDirectory(dir=path.parent) as temp_dir:
        temp_path = Path(temp_dir) / "snapshot.json"
        with temp_path.open("w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
        temp_path.replace(path)


def load_snapshot(path: Path) -> dict:
    """保存したタグ・ベクトルを検証し、再計算せずに返す。"""
    with path.open(encoding="utf-8") as stream:
        data = json.load(stream)
    validate_snapshot(data)
    return data
