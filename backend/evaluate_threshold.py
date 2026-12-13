"""架空の投稿を全組み合わせで比較し、人が判定した組で基準値を検討する。"""

from itertools import combinations

from demo_data import LABELED_PAIRS, NEW_POST, PAST_POSTS
from matching_logic import DEMO_THRESHOLD, cosine_similarity, embed_text, load_model


def compare_posts():
    """各投稿を一度だけベクトル化し、投稿IDの組をキーに類似度を返す。"""
    model = load_model()
    vectors = {
        post["post_id"]: embed_text(model, post["text"])
        for post in [*PAST_POSTS, NEW_POST]
    }
    # 左右を入れ替えても同じ組なので、投稿IDを並べて保存する。
    return {
        (left, right): cosine_similarity(vectors[left], vectors[right])
        for left, right in combinations(sorted(vectors), 2)
    }


if __name__ == "__main__":
    scores = compare_posts()
    print(f"比較した投稿の組数: {len(scores)}")
    # 正解を定めた組だけを判定に使う。未判定の組は誤りとして数えない。
    labeled_scores = []
    for left, right, expected, reason in LABELED_PAIRS:
        score = scores[tuple(sorted((left, right)))]
        labeled_scores.append((score, expected))
        label = "候補にしたい" if expected else "外したい"
        print(f"{left} × {right}  {score:.4f}  {label}  {reason}")

    # 候補の取りこぼしと余分な候補を、丸める前のスコアで数える。
    print("基準値  取りこぼし  余分な候補")
    # 1%刻みの比較に、実際にAPIが使う基準値も含める。
    for threshold in sorted({percent / 100 for percent in range(80, 96)} | {DEMO_THRESHOLD}):
        missed = sum(expected and score < threshold for score, expected in labeled_scores)
        extra = sum(not expected and score >= threshold for score, expected in labeled_scores)
        print(f"{threshold:.4f}      {missed}          {extra}")
