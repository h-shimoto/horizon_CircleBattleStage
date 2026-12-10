"""架空の投稿を使い、タグ付けから候補抽出までをローカルで確認する。"""

from demo_data import MEMBERS, NEW_POST, PAST_POSTS
from matching_logic import analyze_post, find_candidates, load_model

# 事前に判定した12組で取りこぼしがなく、余分な候補が減ったデモ用の暫定値。
DEMO_THRESHOLD = 0.86


if __name__ == "__main__":
    # デモ開始時に一度だけモデルを読み、過去投稿の分析結果を先に準備する。
    model = load_model()
    past_posts = [
        {**post, **analyze_post(model, post["text"])} for post in PAST_POSTS
    ]
    new_post = {**NEW_POST, **analyze_post(model, NEW_POST["text"])}
    candidates = find_candidates(new_post, past_posts, threshold=DEMO_THRESHOLD)

    # 本文とタグを見比べて、どの投稿がその部員の代表に選ばれたかを確認する。
    print("新規投稿:", new_post["text"])
    print("ベクトルの次元:", len(new_post["vector"]))
    print("投稿のタグ:", new_post["tags"])
    print(f"興味が合いそうな人: {len(candidates)}人（デモ用基準値 {DEMO_THRESHOLD}）")
    posts_by_id = {post["post_id"]: post for post in past_posts}
    for candidate in candidates:
        post = posts_by_id[candidate["post_id"]]
        # 候補の部員IDから、デモ用の表示名と学年を取得する。
        member = MEMBERS[candidate["user_id"]]
        print(f"{member['name']}（{member['year']}年） / {post['user_id']} / {post['post_id']} / {post['posted_at']}: {post['text']}")
        print(f"  類似度 {candidate['similarity']:.3f} / 共通タグ {candidate['common_tags']}")
