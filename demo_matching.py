from matching_logic import extract_tags

print(extract_tags("PythonでDiscordボットを作りたい"))
print(extract_tags("Discordで通知を送りたい"))
print(extract_tags("部室の予約をスマホでしたい"))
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