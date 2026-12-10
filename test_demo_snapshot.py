"""ローカル保存で投稿と候補の順序・内容を保てることを確認する。"""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

import numpy as np

from demo_matching import DEMO_THRESHOLD
from demo_snapshot import load_snapshot, prepare_snapshot, save_snapshot
from matching_logic import find_candidates


class DemoSnapshotTests(unittest.TestCase):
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
