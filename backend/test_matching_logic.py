"""モデルをダウンロードせず、既知のベクトルで候補抽出の約束を確認する。"""

import unittest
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
    def test_post_analysis(self):
        # モデルに渡した文字列と、保存用に返したタグ・ベクトルを確認する。
        model = Mock()
        model.encode.return_value = np.ones(384)
        text = "PYTHONとパイソンでDiscordの通知ボットを作る"
        result = analyze_post(model, text)
        model.encode.assert_called_once_with(f"query: {text}", convert_to_numpy=True)
        self.assertEqual(result["tags"], ["python", "Discord", "Bot開発", "自動化"])
        self.assertEqual(result["vector"], [1.0] * 384)
        self.assertEqual(extract_tags("散歩したい"), [])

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

    def test_invalid_saved_vectors(self):
        # 壊れた保存データを候補に混ぜず、どの入力がおかしいかを検出する。
        for invalid in ([0, 0], [1], [[1, 0]], [float("nan"), 0]):
            with self.subTest(vector=invalid), self.assertRaises(ValueError):
                cosine_similarity([1, 0], invalid)


if __name__ == "__main__":
    unittest.main()
