"""鍵や文章モデルを使わずに、マッチ一覧の成立条件と公開項目を確認する。"""

import unittest
from itertools import product
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

with patch.dict("sys.modules", db=Mock(), matching_logic=Mock()):
    import main


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        self.users = {
            "a": {"name": "ソラ", "grade": 2, "contact": "demo_a"},
            "b": {"name": "ラン", "grade": 3, "contact": "demo_b"},
        }
        self.replies = []
        users, likes = Mock(), Mock()
        users.document.side_effect = lambda uid: Mock(
            get=lambda: Mock(exists=uid in self.users, to_dict=lambda: self.users.get(uid))
        )
        likes.where.side_effect = self.query_likes
        main.db.collection.side_effect = {"users": users, "likes": likes}.__getitem__

    def query_likes(self, *, filter):
        docs = [
            Mock(to_dict=Mock(return_value=reply))
            for reply in self.replies
            if reply[filter.field_path] == filter.value
        ]
        return Mock(stream=lambda: docs)

    def test_only_mutual_likes_reveal_name_and_contact(self):
        for ab, ba in product([None, "pass", "like"], repeat=2):
            with self.subTest(ab=ab, ba=ba):
                self.replies = [
                    {"from_user_id": src, "to_user_id": dst, "answer": answer}
                    for src, dst, answer in [("a", "b", ab), ("b", "a", ba)]
                    if answer is not None
                ]
                for uid, other in [("a", "b"), ("b", "a")]:
                    response = self.client.get("/matches", params={"user_id": uid})
                    self.assertEqual(response.status_code, 200)
                    expected = []
                    if ab == ba == "like":
                        expected = [{k: self.users[other][k] for k in ("name", "contact")}]
                    self.assertEqual(response.json(), expected)

    def test_likes_must_be_from_the_same_pair(self):
        self.replies = [
            {"from_user_id": "a", "to_user_id": "b", "answer": "like"},
            {"from_user_id": "c", "to_user_id": "a", "answer": "like"},
            {"from_user_id": "a", "to_user_id": "a", "answer": "like"},
        ]
        self.assertEqual(self.client.get("/matches?user_id=a").json(), [])

    def test_unknown_or_missing_user(self):
        self.assertEqual(self.client.get("/matches?user_id=missing").status_code, 404)
        self.assertEqual(self.client.get("/matches").status_code, 422)
