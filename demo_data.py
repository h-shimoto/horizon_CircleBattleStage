"""F9-1 ローカルデモ用の架空の部員・投稿と、人が本文を読んで選んだ比較例。"""

# 部員IDからデモ画面用の架空の表示名・学年を引く。実在の連絡先は使わない。
MEMBERS = {
    "user_a": {"name": "ソラ", "year": 2},
    "user_b": {"name": "ラン", "year": 3},
    "user_c": {"name": "ハル", "year": 1},
    "user_d": {"name": "トワ", "year": 2},
    "user_e": {"name": "ナツ", "year": 1},
    "user_f": {"name": "イオ", "year": 3},
    "user_g": {"name": "セナ", "year": 2},
    "user_h": {"name": "ミオ", "year": 1},
    "user_i": {"name": "リク", "year": 3},
    "user_j": {"name": "ユノ", "year": 2},
    "user_k": {"name": "ネネ", "year": 1},
    "user_l": {"name": "アオ", "year": 2},
    "user_m": {"name": "マオ", "year": 3},
    "user_n": {"name": "ノア", "year": 1},
    "user_o": {"name": "ナギ", "year": 2},
    "user_p": {"name": "キヨ", "year": 1},
}

# デモで最後に届く新規投稿。タグとベクトルは実行時に本文から生成する。
NEW_POST = {
    "post_id": "post_100",
    "user_id": "user_a",
    "text": "PythonでDiscordの通知ボットを作りたい。",
    "posted_at": "2026-12-09"
}

# 先に登録される過去投稿。元の3投稿はID・本文・日付を引き継いでいる。
PAST_POSTS = [
    {
        "post_id": "post_42",
        "user_id": "user_b",
        "text": "Discordで勉強会の開始を知らせるボットを作りたい。",
        "posted_at": "2026-10-05"
    },
    {
        "post_id": "post_51",
        "user_id": "user_b",
        "text": "Blenderで部室の3Dモデルを作りたい。",
        "posted_at": "2026-11-18"
    },
    {
        "post_id": "post_77",
        "user_id": "user_c",
        "text": "サークルでギターの練習会を開きたい。",
        "posted_at": "2026-11-20"
    },
    {
        "post_id": "post_78",
        "user_id": "user_d",
        "text": "勉強会を忘れがちなので、始まる前に部のチャットへ自動でお知らせを流したい。",
        "posted_at": "2026-09-12"
    },
    {
        "post_id": "post_79",
        "user_id": "user_e",
        "text": "空いている部室がひと目で分かって、その場で予約できるカレンダーを作りたい。",
        "posted_at": "2026-09-18"
    },
    {
        "post_id": "post_80",
        "user_id": "user_f",
        "text": "部屋の利用時間がかぶって困っています。空き枠を選んで申し込める予定表を一緒に作りませんか。",
        "posted_at": "2026-10-02"
    },
    {
        "post_id": "post_81",
        "user_id": "user_g",
        "text": "学祭の来場記録を使って、どの時間帯が一番混むのかグラフにしてみたい。",
        "posted_at": "2026-10-07"
    },
    {
        "post_id": "post_82",
        "user_id": "user_h",
        "text": "去年の文化祭の入場者数を時間別に集計したい。混雑の山を見つけて次のシフトに活かせたらいいな。",
        "posted_at": "2026-11-03"
    },
    {
        "post_id": "post_83",
        "user_id": "user_i",
        "text": "新歓サイトをスマホで片手でも読めるように、文字の大きさとボタンの位置を見直したい。",
        "posted_at": "2026-10-23"
    },
    {
        "post_id": "post_84",
        "user_id": "user_j",
        "text": "入部案内のページ、携帯だと申し込みボタンが小さくて押しにくい。一緒に画面を改善する人を探しています。",
        "posted_at": "2026-12-01"
    },
    {
        "post_id": "post_85",
        "user_id": "user_k",
        "text": "展示に向けて部室を立体で再現中です。机や椅子のモデリングが得意な人と作業したい。",
        "posted_at": "2026-11-05"
    },
    {
        "post_id": "post_86",
        "user_id": "user_l",
        "text": "ギターを始めたばかりです。部活のあとにコードの押さえ方を一緒に練習しませんか。",
        "posted_at": "2026-10-28"
    },
    {
        "post_id": "post_87",
        "user_id": "user_m",
        "text": "Pythonで活動費のレシートを読み取って、会計の表に金額を転記したい。",
        "posted_at": "2026-11-12"
    },
    {
        "post_id": "post_88",
        "user_id": "user_n",
        "text": "レシートの合計を手で写すのが大変。領収書の写真から数字を拾って帳簿に入力する仕組みを試したい。",
        "posted_at": "2026-12-02"
    },
    {
        "post_id": "post_89",
        "user_id": "user_o",
        "text": "新歓で流す短編アニメの効果音を、自分たちで録音して編集してみたい。",
        "posted_at": "2026-11-23"
    },
    {
        "post_id": "post_90",
        "user_id": "user_p",
        "text": "倉庫の貸出ケーブルがよく行方不明になります。棚にQRコードを貼って返却を記録したい。",
        "posted_at": "2026-12-06"
    },
    {
        "post_id": "post_91",
        "user_id": "user_a",
        "text": "Discordで部会の時間を知らせる通知ボットを試しています。",
        "posted_at": "2026-11-26"
    }
]

# 基準値を後で検討するための手作業の期待例。スコア計算や候補選択には使わない。
# 左右の投稿ID、候補にしたいか、判断の理由の順。記載のない組は未判定。
LABELED_PAIRS = [
    ("post_100", "post_42", True, "チャットでの通知ボット。user_bの2投稿のうちこちらを期待"),
    ("post_100", "post_78", True, "キーワードが違っても、チャットで自動通知する目的が同じ"),
    ("post_79", "post_80", True, "部室の空き枠の予約"),
    ("post_81", "post_82", True, "来場者数を時間帯ごとに集計して混雑を知る"),
    ("post_83", "post_84", True, "入部案内のモバイル画面改善"),
    ("post_51", "post_85", True, "部室の3Dモデリング"),
    ("post_77", "post_86", True, "ギターの練習相手探し"),
    ("post_87", "post_88", True, "レシートの読み取りと会計入力"),
    ("post_100", "post_51", False, "同じuser_bでもこちらは3D制作の話"),
    ("post_100", "post_87", False, "Pythonが共通でも、会計入力とチャット通知は目的が異なる"),
    ("post_100", "post_77", False, "チャット通知とギター練習は別の関心"),
    ("post_79", "post_85", False, "部室が共通でも、予約とモデリングは別の関心"),
]
