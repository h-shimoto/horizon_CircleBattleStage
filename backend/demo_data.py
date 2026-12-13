"""F9-1 ローカルデモ用の架空の部員・投稿と、人が本文を読んで選んだ比較例。"""

# usersの文書IDをキーに、表示名・学年・架空のDiscordユーザー名を用意する。
MEMBERS = {
    "u01": {"name": "ソラ", "grade": 2, "contact": "horizon_demo_u01"},
    "u02": {"name": "ラン", "grade": 3, "contact": "horizon_demo_u02"},
    "u03": {"name": "ハル", "grade": 1, "contact": "horizon_demo_u03"},
    "u04": {"name": "トワ", "grade": 2, "contact": "horizon_demo_u04"},
    "u05": {"name": "ナツ", "grade": 1, "contact": "horizon_demo_u05"},
    "u06": {"name": "イオ", "grade": 3, "contact": "horizon_demo_u06"},
    "u07": {"name": "セナ", "grade": 2, "contact": "horizon_demo_u07"},
    "u08": {"name": "ミオ", "grade": 1, "contact": "horizon_demo_u08"},
    "u09": {"name": "リク", "grade": 3, "contact": "horizon_demo_u09"},
    "u10": {"name": "ユノ", "grade": 2, "contact": "horizon_demo_u10"},
    "u11": {"name": "ネネ", "grade": 1, "contact": "horizon_demo_u11"},
    "u12": {"name": "アオ", "grade": 2, "contact": "horizon_demo_u12"},
    "u13": {"name": "マオ", "grade": 3, "contact": "horizon_demo_u13"},
    "u14": {"name": "ノア", "grade": 1, "contact": "horizon_demo_u14"},
    "u15": {"name": "ナギ", "grade": 2, "contact": "horizon_demo_u15"},
    "u16": {"name": "キヨ", "grade": 1, "contact": "horizon_demo_u16"},
}

# post_id はローカル検証用。Firestoreでは自動IDを使う。元の日付に日本時間の正午を補う。
# デモで最後に届く新規投稿。タグとベクトルは実行時に本文から生成する。
NEW_POST = {
    "post_id": "post_100",
    "user_id": "u01",
    "text": "PythonでDiscordの通知ボットを作りたい。",
    "created_at": "2026-12-09T12:00:00+09:00"
}

# 先に登録される過去投稿。元の3投稿はID・本文・日付を引き継いでいる。
PAST_POSTS = [
    {
        "post_id": "post_42",
        "user_id": "u02",
        "text": "Discordで勉強会の開始を知らせるボットを作りたい。",
        "created_at": "2026-10-05T12:00:00+09:00"
    },
    {
        "post_id": "post_51",
        "user_id": "u02",
        "text": "Blenderで部室の3Dモデルを作りたい。",
        "created_at": "2026-11-18T12:00:00+09:00"
    },
    {
        "post_id": "post_77",
        "user_id": "u03",
        "text": "サークルでギターの練習会を開きたい。",
        "created_at": "2026-11-20T12:00:00+09:00"
    },
    {
        "post_id": "post_78",
        "user_id": "u04",
        "text": "勉強会を忘れがちなので、始まる前に部のチャットへ自動でお知らせを流したい。",
        "created_at": "2026-09-12T12:00:00+09:00"
    },
    {
        "post_id": "post_79",
        "user_id": "u05",
        "text": "空いている部室がひと目で分かって、その場で予約できるカレンダーを作りたい。",
        "created_at": "2026-09-18T12:00:00+09:00"
    },
    {
        "post_id": "post_80",
        "user_id": "u06",
        "text": "部屋の利用時間がかぶって困っています。空き枠を選んで申し込める予定表を一緒に作りませんか。",
        "created_at": "2026-10-02T12:00:00+09:00"
    },
    {
        "post_id": "post_81",
        "user_id": "u07",
        "text": "学祭の来場記録を使って、どの時間帯が一番混むのかグラフにしてみたい。",
        "created_at": "2026-10-07T12:00:00+09:00"
    },
    {
        "post_id": "post_82",
        "user_id": "u08",
        "text": "去年の文化祭の入場者数を時間別に集計したい。混雑の山を見つけて次のシフトに活かせたらいいな。",
        "created_at": "2026-11-03T12:00:00+09:00"
    },
    {
        "post_id": "post_83",
        "user_id": "u09",
        "text": "新歓サイトをスマホで片手でも読めるように、文字の大きさとボタンの位置を見直したい。",
        "created_at": "2026-10-23T12:00:00+09:00"
    },
    {
        "post_id": "post_84",
        "user_id": "u10",
        "text": "入部案内のページ、携帯だと申し込みボタンが小さくて押しにくい。一緒に画面を改善する人を探しています。",
        "created_at": "2026-12-01T12:00:00+09:00"
    },
    {
        "post_id": "post_85",
        "user_id": "u11",
        "text": "展示に向けて部室を立体で再現中です。机や椅子のモデリングが得意な人と作業したい。",
        "created_at": "2026-11-05T12:00:00+09:00"
    },
    {
        "post_id": "post_86",
        "user_id": "u12",
        "text": "ギターを始めたばかりです。部活のあとにコードの押さえ方を一緒に練習しませんか。",
        "created_at": "2026-10-28T12:00:00+09:00"
    },
    {
        "post_id": "post_87",
        "user_id": "u13",
        "text": "Pythonで活動費のレシートを読み取って、会計の表に金額を転記したい。",
        "created_at": "2026-11-12T12:00:00+09:00"
    },
    {
        "post_id": "post_88",
        "user_id": "u14",
        "text": "レシートの合計を手で写すのが大変。領収書の写真から数字を拾って帳簿に入力する仕組みを試したい。",
        "created_at": "2026-12-02T12:00:00+09:00"
    },
    {
        "post_id": "post_89",
        "user_id": "u15",
        "text": "新歓で流す短編アニメの効果音を、自分たちで録音して編集してみたい。",
        "created_at": "2026-11-23T12:00:00+09:00"
    },
    {
        "post_id": "post_90",
        "user_id": "u16",
        "text": "倉庫の貸出ケーブルがよく行方不明になります。棚にQRコードを貼って返却を記録したい。",
        "created_at": "2026-12-06T12:00:00+09:00"
    },
    {
        "post_id": "post_91",
        "user_id": "u01",
        "text": "Discordで部会の時間を知らせる通知ボットを試しています。",
        "created_at": "2026-11-26T12:00:00+09:00"
    }
]

# 基準値を後で検討するための手作業の期待例。スコア計算や候補選択には使わない。
# 左右の投稿ID、候補にしたいか、判断の理由の順。記載のない組は未判定。
LABELED_PAIRS = [
    ("post_100", "post_42", True, "チャットでの通知ボット。u02の2投稿のうちこちらを期待"),
    ("post_100", "post_78", True, "キーワードが違っても、チャットで自動通知する目的が同じ"),
    ("post_79", "post_80", True, "部室の空き枠の予約"),
    ("post_81", "post_82", True, "来場者数を時間帯ごとに集計して混雑を知る"),
    ("post_83", "post_84", True, "入部案内のモバイル画面改善"),
    ("post_51", "post_85", True, "部室の3Dモデリング"),
    ("post_77", "post_86", True, "ギターの練習相手探し"),
    ("post_87", "post_88", True, "レシートの読み取りと会計入力"),
    ("post_100", "post_51", False, "同じu02でもこちらは3D制作の話"),
    ("post_100", "post_87", False, "Pythonが共通でも、会計入力とチャット通知は目的が異なる"),
    ("post_100", "post_77", False, "チャット通知とギター練習は別の関心"),
    ("post_79", "post_85", False, "部室が共通でも、予約とモデリングは別の関心"),
]
