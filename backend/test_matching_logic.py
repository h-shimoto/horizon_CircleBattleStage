"""モデルをダウンロードせず、既知のベクトルで候補抽出の約束を確認する。"""

import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from matching_logic import (
    analyze_and_match,
    analyze_post,
    cosine_similarity,
    extract_tags,
    find_candidates,
    load_model,
)


class ApiMatchingTests(unittest.TestCase):
    @patch("matching_logic.load_model")
    def test_candidates_near_threshold(self, load_model):
        # 0.87台のわずかな差を表示用に丸めず、共通タグがなくても基準以上なら返す。
        load_model.return_value.encode.return_value = np.array([1.0] + [0.0] * 383)
        posts = []
        for index, score in enumerate((0.8724, 0.87307, 0.94)):
            # 長さ1のベクトルを作り、先頭の値が新規投稿とのコサイン類似度になるようにする。
            posts.append({
                "user_id": f"user{index}", "post_id": f"post{index}",
                "tags": ["TypeScript"] if index != 1 else [],
                "vector": [score, (1 - score**2)**0.5] + [0.0] * 382,
            })
        result = analyze_and_match("me", "ＴＳでハッカソンに出たい", posts)
        self.assertEqual([c["user_id"] for c in result["candidates"]], ["user2", "user1"])
        self.assertEqual([c["common_tags"] for c in result["candidates"]], [["TypeScript"], []])
        self.assertAlmostEqual(result["candidates"][1]["similarity"], 0.87307)

    @patch("matching_logic.load_model")
    def test_all_past_posts_invalid(self, load_model):
        # 過去投稿がすべて壊れていても、③が新規投稿を保存するための値は返す。
        vector = [1.0] + [0.0] * 383
        load_model.return_value.encode.return_value = np.array(vector)
        broken = {"user_id": "u02", "post_id": "bad", "tags": [], "vector": [0.0] * 384}
        with self.assertLogs("matching_logic", level="WARNING"):
            result = analyze_and_match("u01", "Discord", [broken])
        self.assertEqual(result, {"tags": ["Discord"], "vector": vector, "candidates": []})

    @patch("matching_logic.load_model")
    def test_invalid_new_vector_is_not_ignored(self, load_model):
        # 新規投稿の分析失敗は保存してはいけないので、候補ゼロとして扱わない。
        for vector in (np.zeros(384), np.ones(383), np.full(384, np.nan)):
            with self.subTest(size=vector.size), self.assertRaises(ValueError):
                load_model.return_value.encode.return_value = vector
                analyze_and_match("u01", "Discord", [])

    @patch("matching_logic._model", None)
    @patch("matching_logic.SentenceTransformer")
    def test_preloaded_model_is_reused(self, constructor):
        # ③が起動時にモデルを準備した場合、投稿のたびに作り直さずに使い回す。
        model = load_model()
        constructor.assert_called_once_with("intfloat/multilingual-e5-small")
        model.encode.return_value = np.ones(384)
        analyze_and_match("u01", "散歩", [])
        model.encode.assert_called_once_with("query: 散歩", convert_to_numpy=True)
        constructor.assert_called_once()

    @patch("matching_logic._model", None)
    @patch("matching_logic.SentenceTransformer")
    def test_first_call_and_api_handoff(self, constructor):
        # ④単体でも初回にモデルを読み込み、新規投稿だけを分析する。
        vector = [1.0] + [0.0] * 383
        constructor.return_value.encode.return_value = np.array(vector)
        posts = [
            {"user_id": "u01", "post_id": "own", "tags": ["Discord"], "vector": vector},
            {"user_id": "u02", "post_id": "other", "tags": ["Discord"], "vector": vector},
        ]
        result = analyze_and_match("u01", "Discordのボット", posts)
        constructor.return_value.encode.assert_called_once_with(
            "query: Discordのボット", convert_to_numpy=True
        )
        self.assertEqual(result, {
            "tags": ["Discord", "Bot開発"],
            "vector": vector,
            "candidates": [{
                "user_id": "u02", "post_id": "other",
                "similarity": 1.0, "common_tags": ["Discord"],
            }],
        })
        # 過去投稿がゼロでも、新規投稿の保存に必要な値は得られる。
        self.assertEqual(analyze_and_match("u01", "散歩", []), {
            "tags": [], "vector": vector, "candidates": [],
        })
        constructor.assert_called_once_with("intfloat/multilingual-e5-small")


class MatchingTests(unittest.TestCase):
    def test_tag_aliases_and_word_boundaries(self):
        # 全角・半角・別名が混ざっても1種類につき1タグ。別の技術名の一部は拾わない。
        examples = [
            ("Ｆｌｅｔで部室の予約Ｂｏｔを作りたい", ["Bot開発", "Flet", "部室予約"]),
            ("ＤｉｓｃｏｒｄＢｏｔとﾃﾞｨｽｺｰﾄﾞの連携", ["Discord", "Bot開発"]),
            ("Next.js＋Node.jsとTypeScript、TS", ["TypeScript", "Next.js", "Node.js"]),
            ("JS、JavaScript、ジャバスクリプト", ["JavaScript"]),
            ("JavaとC++、Ｃ＃でUnityのゲーム制作", ["Java", "C++", "C#", "ゲーム開発"]),
            ("ReactでUIを作ってハッカソンに出たい", ["UI設計", "React", "ハッカソン"]),
            ("PyTorchで機械学習と生成ＡＩを試す", ["機械学習", "生成AI"]),
            ("FirestoreとFirebaseをFastAPIから使う", ["FastAPI", "Firebase"]),
            ("GitHubでAtCoderの競プロ記録を管理", ["GitHub", "競技プログラミング"]),
            ("DTMで作曲して動画編集する", ["動画編集", "作曲"]),
            ("robot、ロボット、bottle、supply、community、NoSQL", []),
        ]
        for text, expected in examples:
            with self.subTest(text=text):
                self.assertEqual(extract_tags(text), expected)

    def test_seed_tags_match_dictionary(self):
        # ③に渡した初期データと新しい辞書で、共通タグに使う名前が一致するか検証する。
        path = Path(__file__).with_name("seed_data.json")
        seed = json.loads(path.read_text(encoding="utf-8"))
        for post in seed["posts"]:
            with self.subTest(text=post["text"]):
                self.assertEqual(extract_tags(post["text"]), post["tags"])

    def test_post_analysis(self):
        # モデルに渡した文字列と、保存用に返したタグ・ベクトルを確認する。
        model = Mock()
        # 一部が0でも正常。保存用の値は長さ1に変換せず、そのまま返す。
        vector = [3.0, -4.0] + [0.0] * 382
        model.encode.return_value = np.array(vector, dtype=np.float32)
        text = "PYTHONとパイソンでDiscordの通知ボットを作る"
        result = analyze_post(model, text)
        model.encode.assert_called_once_with(f"query: {text}", convert_to_numpy=True)
        self.assertEqual(result["tags"], ["python", "Discord", "Bot開発", "自動化"])
        self.assertEqual(result["vector"], vector)
        self.assertEqual(extract_tags("散歩したい"), [])

    def test_post_analysis_rejects_invalid_vectors_before_save(self):
        # ③は候補検索の前に投稿を保存するため、分析だけで異常を検出する必要がある。
        model = Mock()
        invalid = {
            "次元不足": np.ones(383),
            "全要素が0": np.zeros(384),
            "NaN": np.array([1.0] * 383 + [np.nan]),
            "正の無限大": np.array([1.0] * 383 + [np.inf]),
            "負の無限大": np.array([1.0] * 383 + [-np.inf]),
        }
        for case, vector in invalid.items():
            with self.subTest(case=case), self.assertRaises(ValueError):
                model.encode.return_value = vector
                analyze_post(model, "Discordの通知ボットを作りたい")

    def test_demo_tags(self):
        # 同じテーマの言い換え、表記ゆれ、混同しやすい別テーマを確認する。
        examples = [
            ("部室の机をBlenderで3Dモデリングしたい", ["3D制作"]),
            ("部屋の空き枠を選ぶ", ["部室予約"]),
            ("映画の予約をしたあと部活に行く", []),
            ("部室でギターの練習", ["ギター"]),
            ("React.jsとFLETでUIを設計", ["UI設計", "React", "Flet"]),
            ("build a leaflet about a chemical reaction", []),
            ("Kaggleのデータを集計して可視化", ["データ分析"]),
            ("レシートから自動で帳簿に転記", ["自動化", "会計"]),
            ("効果音を録音して音声編集", ["音声制作"]),
            ("貸し出し管理用に返却を記録", ["貸出管理"]),
        ]
        for text, expected in examples:
            with self.subTest(text=text):
                self.assertEqual(extract_tags(text), expected)

    def test_best_post_per_other_member(self):
        # 同じ部員の2投稿、自分の投稿、基準ぴったり・基準未満の投稿を混ぜる。
        new_post = {"user_id": "me", "vector": [1, 0], "tags": ["python", "Discord"]}
        past_posts = [
            {"user_id": "me", "post_id": "own", "vector": [1, 0], "tags": []},
            {"user_id": "b", "post_id": "older", "vector": [4, 3], "tags": ["python"]},
            {"user_id": "c", "post_id": "boundary", "vector": [3, 4], "tags": []},
            {"user_id": "b", "post_id": "closest", "vector": [1, 0], "tags": ["Discord"]},
            {"user_id": "d", "post_id": "unrelated", "vector": [0, 1], "tags": ["python"]},
        ]
        expected = [
            {"user_id": "b", "post_id": "closest", "similarity": 1.0, "common_tags": ["Discord"]},
            {"user_id": "c", "post_id": "boundary", "similarity": 0.6, "common_tags": []},
        ]
        self.assertEqual(find_candidates(new_post, past_posts, 0.6), expected)
        self.assertEqual(find_candidates(new_post, list(reversed(past_posts)), 0.6), expected)

    @patch("matching_logic.load_model")
    def test_six_eligible_members_reach_pair_check(self, load_model):
        # 1人が既存ペアでも残り5人を保存できるよう、照合前の6人全員を返す。
        load_model.return_value.encode.return_value = np.array([1.0] + [0.0] * 383)
        posts = [
            {"user_id": f"u{i:02d}", "post_id": f"post_{i}",
             "vector": [1.0, i / 20] + [0.0] * 382, "tags": []}
            for i in range(7, 1, -1)
        ]
        candidates = analyze_and_match("u01", "テスト", posts)["candidates"]
        self.assertEqual([c["user_id"] for c in candidates], ["u02", "u03", "u04", "u05", "u06", "u07"])

    def test_skip_only_broken_posts(self):
        # 同じ人の別の投稿も残し、壊れた行の前後で順位や共通タグが変わらないことを確認する。
        new = {"user_id": "me", "vector": [1, 0], "tags": ["Discord"]}
        good = {"user_id": "a", "post_id": "valid", "tags": ["Discord"], "vector": [4, 3]}
        best = {"user_id": "b", "post_id": "best", "tags": [], "vector": [1, 0]}
        broken = {**good, "post_id": "broken", "vector": [1, 0]}
        invalid = [
            None, {}, {**broken, "user_id": []}, {**broken, "post_id": " "},
            {**broken, "tags": None}, {**broken, "tags": "Discord"}, {**broken, "tags": [1]},
            {**broken, "vector": None}, {**broken, "vector": [0, 0]},
            {**broken, "vector": [1]}, {**broken, "vector": [[1, 0]]},
            {**broken, "vector": [float("inf"), 0]}, {**broken, "vector": [float("nan"), 0]},
            {**broken, "vector": ["1", 0]}, {**broken, "vector": [True, 0]},
        ]
        # 必須項目が欠けた場合も、その投稿だけを除く。
        invalid.extend({k: v for k, v in broken.items() if k != key} for key in broken)
        with self.assertLogs("matching_logic", level="WARNING") as logs:
            result = find_candidates(new, [good, *invalid, best], 0.6)
        self.assertEqual(result, find_candidates(new, [good, best], 0.6))
        self.assertEqual(len(logs.records), 1)
        self.assertIn(f"{len(invalid)}件", logs.output[0])

    def test_invalid_saved_vectors(self):
        # 壊れた保存データを候補に混ぜず、どの入力がおかしいかを検出する。
        for invalid in ([0, 0], [1], [[1, 0]], [float("nan"), 0]):
            with self.subTest(vector=invalid), self.assertRaises(ValueError):
                cosine_similarity([1, 0], invalid)


if __name__ == "__main__":
    unittest.main()
