"""デモ投稿の本文からタグを抽出する。"""

import re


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
