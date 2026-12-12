"""投稿のタグ付け、ベクトル化、部員ごとの候補抽出を行う。"""

import re
from threading import Lock

import numpy as np
from sentence_transformers import SentenceTransformer


# デモ5例の期待候補を全員拾えた暫定値。③の呼び出しとローカル再生で共用する。
DEMO_THRESHOLD = 0.87

# 同一プロセスの初回呼び出しが重なっても、モデルは一度だけ作る。
_model: SentenceTransformer | None = None
_model_lock = Lock()


# ローカルデモ用の辞書案。キーは候補カードに渡すタグ名、値は本文から拾う表記。
TAG_KEYWORDS = {
    "python": ["python", "パイソン"],
    "Discord": ["discord", "ディスコード"],
    "Bot開発": ["bot", "ボット"],
    "3D制作": ["3d", "blender", "モデリング", "立体で再現"],
    "データ分析": ["データ分析", "集計", "可視化", "グラフに", "kaggle"],
    "UI設計": ["ui", "ユーザーインターフェース", "画面設計", "画面を改善", "ボタンの位置"],
    "React": ["react", "reactjs"],
    "Flet": ["flet"],
    "自動化": ["自動化", "自動で", "自動通知", "通知ボット", "通知bot"],
    "部室予約": ["予約", "空き枠", "利用申請"],
    "会計": ["会計", "精算", "領収書", "レシート", "帳簿"],
    "ギター": ["ギター", "guitar"],
    "音声制作": ["効果音", "音声編集", "音声制作"],
    "貸出管理": ["貸出管理", "貸出ケーブル", "返却を記録", "貸し出し管理"],
}


def extract_tags(text: str) -> list[str]:
    """大文字・小文字を区別せず、本文にキーワードがあるタグを辞書の登録順に返す。"""
    normalized_text = text.casefold()
    # 短い英語の技術名を英単語単位で比較し、build の ui や reaction の react を除く。
    english_words = set(re.findall(r"[a-z0-9]+", normalized_text))
    tags = []

    # 同じタグのキーワードが複数見つかっても、タグを追加するのは一度だけ。
    for tag, keywords in TAG_KEYWORDS.items():
        # 「部室の3D制作」や「映画の予約」に部室予約を付けないため、場所と用途の両方を見る。
        if tag == "部室予約" and not any(room in text for room in ("部室", "部屋")):
            continue
        if any(
            keyword in english_words if keyword in {"ui", "react", "reactjs", "flet"}
            else keyword.casefold() in normalized_text
            for keyword in keywords
        ):
            tags.append(tag)

    return tags


def load_model() -> SentenceTransformer:
    """事前準備または初回の分析でモデルを読み込み、以降は同じモデルを返す。"""
    global _model
    with _model_lock:
        if _model is None:
            _model = SentenceTransformer("intfloat/multilingual-e5-small")
        return _model


# 初期版の関数名を使う呼び出し元も同じモデルを取得できるようにする。
lad_model = load_model


def embed_text(model: SentenceTransformer, text: str) -> list[float]:
    """新規・過去の投稿に同じ接頭辞を付け、384次元の数値リストにする。"""
    vector = model.encode(f"query: {text}", convert_to_numpy=True)
    return vector.tolist()


def analyze_post(model: SentenceTransformer, text: str) -> dict:
    """③に渡す新規投稿の分析結果。デモ投稿の準備にも同じ処理を使う。"""
    return {"tags": extract_tags(text), "vector": embed_text(model, text)}


def cosine_similarity(left, right) -> float:
    """2つのベクトルの向きがどの程度近いかを、内積と長さから求める。"""
    left_vector = np.asarray(left, dtype=float)
    right_vector = np.asarray(right, dtype=float)
    if left_vector.ndim != 1 or left_vector.shape != right_vector.shape:
        raise ValueError("比較するベクトルは同じ次元数の一次元配列にしてください")
    if not (np.isfinite(left_vector).all() and np.isfinite(right_vector).all()):
        raise ValueError("ベクトルの要素は有限の数値にしてください")

    # 長さが0では向きが定まらず、類似度を計算できない。
    length_product = np.linalg.norm(left_vector) * np.linalg.norm(right_vector)
    if length_product == 0:
        raise ValueError("長さが0のベクトルは比較できません")

    score = np.dot(left_vector, right_vector) / length_product
    return float(np.clip(score, -1.0, 1.0))


def find_candidates(new_post: dict, past_posts: list[dict], threshold: float) -> list[dict]:
    """分析済みの投稿から、基準値以上の相手を部員ごとに1人ずつ類似度順で返す。"""
    best_by_user = {}
    for post in past_posts:
        user_id = post["user_id"]
        if user_id == new_post["user_id"]:
            continue

        # 過去投稿の保存済みベクトルを使う。投稿時期による絞り込みは行わない。
        score = cosine_similarity(new_post["vector"], post["vector"])
        previous = best_by_user.get(user_id)
        if score < threshold or (previous is not None and score <= previous["similarity"]):
            continue

        # 採用した1投稿との共通タグだけを返す。空でも類似度を満たせば候補になる。
        best_by_user[user_id] = {
            "user_id": user_id,
            "post_id": post["post_id"],
            "similarity": score,
            "common_tags": [tag for tag in new_post["tags"] if tag in post["tags"]],
        }

    # 既存ペアの情報がない段階では、新規5人の上限をここでかけない。
    return sorted(best_by_user.values(), key=lambda candidate: candidate["similarity"], reverse=True)


def analyze_and_match(new_user_id: str, new_text: str, other_posts: list[dict]) -> dict:
    """③から新規投稿と保存済みの過去投稿を受け取り、分析結果と候補をまとめて返す。"""
    # 本文をモデルに渡すのは新規投稿だけ。過去投稿のタグとベクトルは再利用する。
    analysis = analyze_post(load_model(), new_text)
    new_post = {"user_id": new_user_id, **analysis}
    # デモ等で本人の投稿が混ざっても、find_candidates が比較前に除外する。
    candidates = find_candidates(new_post, other_posts, threshold=DEMO_THRESHOLD)
    return {**analysis, "candidates": candidates}
