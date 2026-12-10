"""架空の投稿を使い、タグ付けから候補抽出までをローカルで確認する。"""

from matching_logic import analyze_post, find_candidates, load_model

# 候補を探したい部員の新しい投稿。
NEW_POST = {
    "user_id": "user_a",
    "text": "PythonでDiscordの通知ボットを作りたい。",
}

# 同じ部員が異なるテーマを投稿した例と、別の部員の例を比較に使う。
PAST_POSTS = [
    {
        "post_id": "post_42",
        "user_id": "user_b",
        "text": "Discordで勉強会の開始を知らせるボットを作りたい。",
        "posted_at": "2026-10-05",
    },
    {
        "post_id": "post_51",
        "user_id": "user_b",
        "text": "Blenderで部室の3Dモデルを作りたい。",
        "posted_at": "2026-11-18",
    },
    {
        "post_id": "post_77",
        "user_id": "user_c",
        "text": "サークルでギターの練習会を開きたい。",
        "posted_at": "2026-11-20",
    },
]

# 試走専用の値。本番の基準値は、デモ投稿を増やしてから決める。
DEMO_THRESHOLD = 0.85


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
        print(f"{post['user_id']} / {post['post_id']} / {post['posted_at']}: {post['text']}")
        print(f"  類似度 {candidate['similarity']:.3f} / 共通タグ {candidate['common_tags']}")
