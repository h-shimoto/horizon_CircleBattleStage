"""投稿のタグ付け、ベクトル化、部員ごとの候補抽出を行う。"""

import logging
import re
import unicodedata
from threading import Lock

import numpy as np
from sentence_transformers import SentenceTransformer


# 投稿の本文や個人情報を出さず、比較できなかった件数だけを記録する。
logger = logging.getLogger(__name__)

# 期待する相手の最低値（約0.87307）に少し余裕を残す。③とデモで同じ値を使う。
DEMO_THRESHOLD = 0.8725

# 同一プロセスの初回呼び出しが重なっても、モデルは一度だけ作る。
_model: SentenceTransformer | None = None
_model_lock = Lock()


# キーは保存済み投稿と照合するタグ名。表記ゆれは値の側に追加し、既存の名前を保つ。
TAG_KEYWORDS = {
    "python": ["python", "python3", "パイソン"],
    "Discord": ["discord", "discordbot", "ディスコード"],
    "Bot開発": ["bot", "discordbot", "chatbot", "ボット"],
    "3D制作": ["3d", "blender", "モデリング", "立体で再現"],
    "データ分析": ["データ分析", "データ解析", "集計", "可視化", "グラフに", "kaggle", "pandas"],
    "UI設計": ["ui", "ユーザーインターフェース", "画面設計", "画面を改善", "ボタンの位置", "figma"],
    "React": ["react", "reactjs"],
    "Flet": ["flet"],
    "自動化": ["自動化", "自動で", "自動通知", "通知ボット", "通知bot"],
    "部室予約": ["予約", "空き枠", "利用申請", "空室確認"],
    "会計": ["会計", "精算", "領収書", "レシート", "帳簿"],
    "ギター": ["ギター", "guitar"],
    "音声制作": ["効果音", "音声編集", "音声制作"],
    "貸出管理": ["貸出管理", "貸出ケーブル", "返却を記録", "貸し出し管理"],

    # 言語・フレームワークと、チーム開発で使うツール。
    "JavaScript": ["javascript", "js", "ジャバスクリプト"],
    "TypeScript": ["typescript", "ts", "タイプスクリプト"],
    "Java": ["java", "ジャバ"],
    "C++": ["c++", "シープラ"],
    "C#": ["c#", "シーシャープ"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "Vue": ["vue", "vuejs"],
    "Next.js": ["next.js", "nextjs"],
    "Node.js": ["node.js", "nodejs"],
    "FastAPI": ["fastapi"],
    "Django": ["django", "ジャンゴ"],
    "Flutter": ["flutter", "フラッター"],
    "Firebase": ["firebase", "firestore"],
    "SQL": ["sql", "mysql", "postgresql", "sqlite"],
    "GitHub": ["github", "ギットハブ"],
    "Docker": ["docker", "ドッカー"],

    # 活動や制作テーマは使用言語とは別に拾う。
    "Web開発": ["web開発", "webアプリ", "webサイト", "ウェブアプリ", "ウェブサイト", "サイト制作"],
    "ハッカソン": ["ハッカソン", "hackathon"],
    "競技プログラミング": ["競技プログラミング", "競プロ", "atcoder"],
    "機械学習": ["機械学習", "深層学習", "ディープラーニング", "pytorch", "tensorflow"],
    "生成AI": ["生成ai", "大規模言語モデル", "llm", "chatgpt"],
    "ゲーム開発": ["ゲーム開発", "ゲーム制作", "ゲームを作", "ゲーム作り", "unity", "godot", "unreal engine"],
    "動画編集": ["動画編集", "動画を編集", "映像編集", "premiere pro", "davinci resolve"],
    "イラスト": ["イラスト", "お絵描き", "クリスタ", "clip studio"],
    "作曲": ["作曲", "楽曲制作", "dtm", "ボカロ"],
}


def _matches_keyword(keyword: str, text: str) -> bool:
    """英語の技術名は日本語に隣接しても拾い、英単語の一部や拡張子とは区別する。"""
    if keyword.isascii():
        # JavaScriptのJava、robotのbot、Next.jsのjsなどの誤検出を防ぐ。
        prefix = r"(?<![a-z0-9.])" if keyword in {"js", "ts"} else r"(?<![a-z0-9])"
        return re.search(prefix + re.escape(keyword) + r"(?![a-z0-9])", text) is not None
    if keyword == "ボット":
        return re.search(r"(?<!ロ)ボット", text) is not None
    if keyword == "ジャバ":
        return "ジャバ" in text.replace("ジャバスクリプト", "")
    return keyword in text


def extract_tags(text: str) -> list[str]:
    """タグ判定だけ全角・半角と大小文字をそろえ、元の本文はベクトル化用に保つ。"""
    normalized_text = unicodedata.normalize("NFKC", text).casefold()
    tags = []

    # 同じタグのキーワードが複数見つかっても、タグを追加するのは一度だけ。
    for tag, keywords in TAG_KEYWORDS.items():
        # 「部室の3D制作」や「映画の予約」に部室予約を付けないため、場所と用途の両方を見る。
        if tag == "部室予約" and not any(room in normalized_text for room in ("部室", "部屋")):
            continue
        if any(_matches_keyword(keyword, normalized_text) for keyword in keywords):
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
    # モデルを取り違えた場合に、既存の投稿と比較できない次元の値を保存させない。
    if vector.shape != (384,):
        raise ValueError("モデルの出力は384次元のベクトルである必要があります")
    # ③は候補検索より先に投稿を保存する。ここで比較可能か確認し、元の値を返す。
    _validated_vector_and_norm(vector)
    return vector.tolist()


def analyze_post(model: SentenceTransformer, text: str) -> dict:
    """③に渡す新規投稿の分析結果。デモ投稿の準備にも同じ処理を使う。"""
    return {"tags": extract_tags(text), "vector": embed_text(model, text)}


def _validated_vector_and_norm(values) -> tuple[np.ndarray, float]:
    """投稿の分析時と候補の比較時に同じ基準で検査し、ベクトルと長さを返す。"""
    # Firestoreのリストに混ざった文字列や真偽値を数値として扱わない。
    if isinstance(values, list) and not all(type(x) in (int, float) for x in values):
        raise ValueError("ベクトルの要素は数値にしてください")
    vector = np.asarray(values)
    if vector.ndim != 1 or vector.dtype.kind not in "iuf":
        raise ValueError("ベクトルは一次元の数値配列にしてください")
    vector = vector.astype(float, copy=False)
    # NaNや無限大を含むと長さも有限にならず、全要素が0だと向きが定まらない。
    length = np.linalg.norm(vector)
    if not np.isfinite(length) or length == 0:
        raise ValueError("長さが0または有限でないベクトルは比較できません")
    return vector, length


def _unit_vector(values) -> np.ndarray:
    """類似度を計算するときだけ、向きを保ったまま長さを1にそろえる。"""
    vector, length = _validated_vector_and_norm(values)
    return vector / length


def _similarity_to(unit_vector: np.ndarray, other) -> float:
    """正規化済みの基準ベクトルと比較相手の内積からコサイン類似度を求める。"""
    other_unit = _unit_vector(other)
    if unit_vector.shape != other_unit.shape:
        raise ValueError("比較するベクトルは同じ次元数にしてください")
    return float(np.clip(np.dot(unit_vector, other_unit), -1.0, 1.0))


def cosine_similarity(left, right) -> float:
    """単独で比較する場合は、左右どちらのベクトルの異常も呼び出し元に伝える。"""
    return _similarity_to(_unit_vector(left), right)


def _has_post_metadata(post) -> bool:
    """候補に必要な2つのIDとタグを確認する。タグが空の投稿も比較対象に含める。"""
    if not isinstance(post, dict):
        return False
    for key in ("user_id", "post_id"):
        if not isinstance(post.get(key), str) or not post[key].strip():
            return False
    tags = post.get("tags")
    return isinstance(tags, list) and all(isinstance(tag, str) for tag in tags)


def find_candidates(new_post: dict, past_posts: list[dict], threshold: float) -> list[dict]:
    """分析済みの投稿から、基準値以上の相手を部員ごとに1人ずつ類似度順で返す。"""
    # 新規投稿の異常は過去投稿の異常と区別し、比較対象がゼロでも呼び出し元に伝える。
    new_vector = _unit_vector(new_post["vector"])
    best_by_user = {}
    skipped = 0
    for post in past_posts:
        if not _has_post_metadata(post):
            skipped += 1
            continue
        user_id = post["user_id"]
        if user_id == new_post["user_id"]:
            continue

        # 壊れた過去投稿だけを除き、同じ部員の別の投稿も引き続き比較する。
        try:
            score = _similarity_to(new_vector, post.get("vector"))
        except ValueError:
            skipped += 1
            continue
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

    if skipped:
        logger.warning("ID・タグ・ベクトルが不正な過去投稿を%d件除外しました", skipped)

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
