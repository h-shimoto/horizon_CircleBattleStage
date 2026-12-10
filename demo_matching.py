from matching_logic import embed_text, load_model

NEW_POST = {
    "user_id": "user_a",
    "text": "PythonでDiscordの通知ボットを作りたい。",
}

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

if __name__ == "__main__":
    model = load_model()
    vector = embed_text(model, NEW_POST["text"])
    print("ベクトルの次元:", len(vector))