"""ローカル保存で投稿と候補の順序・内容を保てることを確認する。"""

import json
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

import numpy as np

from demo_data import NEW_POST, PAST_POSTS
from demo_snapshot import export_seed_data, load_snapshot, prepare_seed_data, prepare_snapshot, save_snapshot
from matching_logic import DEMO_THRESHOLD, find_candidates


class DemoSnapshotTests(unittest.TestCase):
    def test_seed_data_fields(self):
        # ③に渡す部員と過去投稿の構成を、Firestoreへの接続なしで確認する。
        model = Mock()
        model.encode.return_value = np.ones(384)
        data = prepare_seed_data(model)
        self.assertEqual(set(data["users"]), {f"u{i:02d}" for i in range(1, 17)})
        for member in data["users"].values():
            self.assertEqual(set(member), {"name", "grade", "contact"})
            self.assertIs(type(member["grade"]), int)
            self.assertTrue(member["contact"])
        self.assertEqual(len(data["posts"]), 17)
        for post in data["posts"]:
            self.assertEqual(set(post), {"user_id", "text", "tags", "vector", "created_at"})
            self.assertIn(post["user_id"], data["users"])
            self.assertNotEqual(post["text"], NEW_POST["text"])
            self.assertIsInstance(post["created_at"], datetime)
            self.assertIsNotNone(post["created_at"].utcoffset())
            self.assertEqual(post["vector"], [1.0] * 384)

    def test_seed_json_for_backend(self):
        # ③の読み込み処理と同じように、ファイルから日時と分析結果を復元して確認する。
        model = Mock()
        model.encode.return_value = np.arange(384, dtype=float)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "初期データ.json"
            export_seed_data(path, model)
            data = json.loads(path.read_text(encoding="utf-8"))

        self.assertEqual(set(data), {"users", "posts"})
        self.assertEqual(len(data["users"]), 16)
        self.assertEqual(model.encode.call_count, len(PAST_POSTS))
        for post, original in zip(data["posts"], PAST_POSTS, strict=True):
            self.assertEqual(set(post), {"user_id", "text", "created_at", "tags", "vector"})
            self.assertIn(post["user_id"], data["users"])
            self.assertEqual(post["text"], original["text"])
            self.assertEqual(post["vector"], model.encode.return_value.tolist())
            restored = datetime.fromisoformat(post["created_at"])
            self.assertIsNotNone(restored.utcoffset())
            self.assertEqual(restored, datetime.fromisoformat(original["created_at"]))

    def test_seed_export_preserves_previous_file_on_error(self):
        # 分析結果が不完全なときは、前回③に渡せたファイルを上書きしない。
        model = Mock()
        model.encode.return_value = np.ones(383)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "seed_data.json"
            path.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "384"):
                export_seed_data(path, model)
            self.assertEqual(path.read_bytes(), b"{}")

    def test_legacy_snapshot(self):
        # 旧版のID・学年・日付を持つJSONも、元の投稿者と対応付けて読み込める。
        data = {
            "members": {"user_a": {"name": "ソラ", "year": 2}},
            "new_post": {
                "user_id": "user_a", "post_id": "post_100", "posted_at": "2026-12-09",
                "text": "散歩", "tags": [], "vector": [1.0] * 384,
            },
            "past_posts": [],
        }
        with TemporaryDirectory() as directory:
            path = Path(directory) / "legacy.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual(load_snapshot(path), data)

    def test_round_trip(self):
        # 実モデルの取得を省き、384要素すべての保存と復元をテストする。
        model = Mock()
        model.encode.return_value = np.arange(384, dtype=float)
        data = prepare_snapshot(model)
        before = find_candidates(data["new_post"], data["past_posts"], DEMO_THRESHOLD)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "部員と投稿.json"
            save_snapshot(path, data)
            restored = load_snapshot(path)

        self.assertEqual(restored, data)
        after = find_candidates(restored["new_post"], restored["past_posts"], DEMO_THRESHOLD)
        self.assertEqual(after, before)

    def test_reject_incomplete_saved_post(self):
        # 不正な書き出しで以前のデータを壊さず、壊れたファイルの読込も検出する。
        model = Mock()
        model.encode.return_value = np.ones(384)
        data = prepare_snapshot(model)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "demo.json"
            save_snapshot(path, data)
            original = path.read_bytes()
            data["past_posts"][0]["vector"].pop()
            with self.assertRaisesRegex(ValueError, "384"):
                save_snapshot(path, data)
            self.assertEqual(path.read_bytes(), original)
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "384"):
                load_snapshot(path)
