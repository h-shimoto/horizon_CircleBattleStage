// 候補1人分のデータ型（けいじのAPIから受け取る想定の形）
export interface Candidate {
  candidateId: string; // 候補ペアのID
  userId: string;      // 相手のユーザーID
  name: string;        // 名前
  grade: string;       // 学年（例: "2年"）
  commonTags: string[]; // 共通のタグ（0個のときは空配列 []）
  postText: string;    // 相手のつぶやき
  postedAt: string;    // 投稿日（例: "2026/12/08"）
}

// 動作確認用の仮データ（共通タグあり・なし・0人になるパターンを試せる）
export const MOCK_CANDIDATES: Candidate[] = [
  {
    candidateId: "cand_1",
    userId: "user_a",
    name: "ケイジ",
    grade: "2年",
    commonTags: ["Python", "Bot開発", "自動化"],
    postText: "Fletで部室の予約botを作りたいと思っています！一緒に設計できる人いませんか？",
    postedAt: "2026/12/08",
  },
  {
    candidateId: "cand_2",
    userId: "user_b",
    name: "ユウキ",
    grade: "2年",
    commonTags: ["React", "ハッカソン"],
    postText: "フロントエンドのUIデザインを作るのが好きです。チーム開発経験積みたいです！",
    postedAt: "2026/12/07",
  },
  {
    candidateId: "cand_3",
    userId: "user_c",
    name: "リュウト",
    grade: "2年",
    commonTags: [], // 共通タグが0個のケース（タグ欄を非表示にするテスト用）
    postText: "最近データ分析の勉強を始めました。Kaggleに一緒に出られる仲間を探してます。",
    postedAt: "2026/12/05",
  },
];