"""架空の投稿を使い、タグ付けから候補抽出までをローカルで確認する。"""

import argparse
from pathlib import Path

from demo_snapshot import export_seed_data, load_snapshot, prepare_snapshot, save_snapshot
from matching_logic import DEMO_THRESHOLD, analyze_and_match, find_candidates, load_model


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    files = parser.add_mutually_exclusive_group()
    files.add_argument("--export", type=Path, metavar="FILE", help="ローカル再生用のJSONを保存")
    files.add_argument("--export-seed", type=Path, metavar="FILE", help="③に渡すusersとpostsをJSONに保存")
    files.add_argument("--load", type=Path, metavar="FILE", help="JSONの保存済みデータでデモを再生")
    parser.add_argument("--text", help="再生時にソラの新しい本文を1件だけ分析して比較")
    args = parser.parse_args()
    if args.text is not None and (args.load is None or not args.text.strip()):
        parser.error("--text は --load と一緒に、空白以外の本文を指定してください")

    # 初期投入用の出力では、実演用の新規投稿の分析や候補の作成を行わない。
    if args.export_seed:
        export_seed_data(args.export_seed, load_model())
        print(f"③用の部員と過去投稿を保存しました: {args.export_seed.resolve()}")
        raise SystemExit(0)

    # 通常のデモはモデルを一度読み込み、再生時はファイルから部員と分析結果を復元する。
    if args.load:
        data = load_snapshot(args.load)
    else:
        data = prepare_snapshot(load_model())
        if args.export:
            save_snapshot(args.export, data)

    new_post = data["new_post"]
    past_posts = data["past_posts"]
    if args.text is not None:
        # 別の本文で試すときも、過去投稿のベクトルは保存したものを使う。
        past_posts = [*past_posts, new_post]
        result = analyze_and_match(new_post["user_id"], args.text, past_posts)
        new_post = {"text": args.text, **result}
        candidates = result["candidates"]
    else:
        # 保存済みの投稿例を再生するときにはモデルを呼ばずに候補を計算する。
        candidates = find_candidates(new_post, past_posts, threshold=DEMO_THRESHOLD)

    # 本文とタグを見比べて、どの投稿がその部員の代表に選ばれたかを確認する。
    print("新規投稿:", new_post["text"])
    print("ベクトルの次元:", len(new_post["vector"]))
    print("投稿のタグ:", new_post["tags"])
    print(f"興味が合いそうな人: {len(candidates)}人（デモ用基準値 {DEMO_THRESHOLD}）")
    posts_by_id = {post["post_id"]: post for post in past_posts}
    for candidate in candidates:
        post = posts_by_id[candidate["post_id"]]
        # 候補の部員IDから、デモ用の表示名と学年を取得する。
        member = data["members"][candidate["user_id"]]
        # 旧版のJSONでは学年と投稿日時が year・posted_at で保存されている。
        grade = member.get("grade", member.get("year"))
        created_at = post.get("created_at", post.get("posted_at"))
        print(f"{member['name']}（{grade}年） / {post['user_id']} / {post['post_id']} / {created_at}: {post['text']}")
        print(f"  類似度 {candidate['similarity']:.3f} / 共通タグ {candidate['common_tags']}")
