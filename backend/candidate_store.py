from datetime import datetime, timedelta, timezone

from firebase_admin import firestore

from db import db

MAX_NEW_PAIRS = 5      # 1回の投稿で新しく作る（出し直す）候補ペアの上限（要件F4。人数は調整可）
PASS_MEMORY_DAYS = 7   # pass したタグを覚えておく日数。これを過ぎたら忘れる（F4-4）


def make_pair_id(user_a: str, user_b: str) -> str:
    """2人のIDを並べ替えてつなぐ。A→B と B→A が同じIDになる"""
    first, second = sorted([user_a, user_b])
    return f"{first}_{second}"


def recent_passed_tags(passed_tags: dict, now: datetime) -> set[str]:
    """pass したタグのうち、まだ覚えている（PASS_MEMORY_DAYS 日以内の）タグだけを返す。

    passed_tags は {タグ: pass した日時} の辞書（候補ペアに保存してある）
    """
    limit = now - timedelta(days=PASS_MEMORY_DAYS)
    return {tag for tag, passed_at in passed_tags.items() if passed_at > limit}


def decide(pair: dict | None, answers: list, new_tags: list[str], similarity: float, now: datetime,
           last_pass_at: datetime | None = None) -> str:
    """すでにあるペアと返事を見て、どうするかを決める（F4-3・F4-4）。

    渡すもの
      pair         : 今のペアの中身（まだペアがなければ None）
      answers      : 2人の返事。1人分は "like"・"pass"・None（まだ返事していない）
      new_tags     : 新しい投稿での共通タグ
      similarity   : 新しい投稿での似ている度合い
      last_pass_at : いちばん新しい pass の日時（pass がなければ None）
    返すもの（どれか1つ）
      "new"        : 新しくペアを作る
      "resurface"  : 出し直す（2人の返事を消して、新しい投稿の内容にする）
      "update"     : 新しい投稿の内容に更新する（返事はそのまま）
      それ以外     : 何もしない理由
    """
    if pair is None:
        return "new"

    # 0. メモだけのペア（投稿の削除で、user_ids と passed_tags だけが残ったペア。12/18 追加）
    #    → 7日以内に pass した話題だけ（共通タグが空も含む）なら出さない。それ以外は新しいペアとして出す
    if "posts" not in pair:
        passed = recent_passed_tags(pair.get("passed_tags", {}), now)
        if passed and all(tag in passed for tag in new_tags):
            return "skip_same_tags"
        return "new"

    # 1. 2人とも like → マッチが成立しているので、何もしない
    if answers == ["like", "like"]:
        return "skip_matched"

    # 2. だれかが pass している → 新しい話題なら出し直す（F4-4）
    if "pass" in answers:
        # ② 新しい共通タグが空なら、最後の pass から7日たっているときだけ出し直す
        #    （7日たてば pass の記録を全部忘れて、初めてのペアと同じ扱いにする。12/15 ゆうきと決めた）
        if not new_tags:
            limit = now - timedelta(days=PASS_MEMORY_DAYS)
            if last_pass_at is not None and last_pass_at <= limit:
                return "resurface"
            return "skip_no_tags"
        # ①③ 覚えている pass したタグにないタグが1つでもあれば、出し直す
        passed = recent_passed_tags(pair.get("passed_tags", {}), now)
        if any(tag not in passed for tag in new_tags):
            return "resurface"
        return "skip_same_tags"

    # 3. 片方だけ like で、もう片方はまだ → 相手の返事を待っているので、何もしない
    if "like" in answers:
        return "skip_waiting"

    # 4. 2人ともまだ返事していない → 似ている度合いが上がったときだけ更新する
    #    ただし、出し直したペアには前の pass のメモ（passed_tags）が残っている。
    #    新しい共通タグが全部「7日以内に pass した話題」なら書き換えない
    #    （書き換えると、パスした話題のカードがまた出てしまうため。PR #17 レビュー②）
    #    共通タグが空のときも、7日以内の pass のメモがあれば書き換えない（2. と同じ考え方）
    passed = recent_passed_tags(pair.get("passed_tags", {}), now)
    if passed and all(tag in passed for tag in new_tags):
        return "skip_same_tags"
    if similarity > pair["similarity"]:
        return "update"
    return "skip_not_higher"


SKIP_MESSAGES = {
    "skip_matched": "そのまま（マッチ成立）",
    "skip_no_tags": "そのまま（共通タグがなく、pass から7日たっていない）",
    "skip_same_tags": "そのまま（pass したタグと同じ話題）",
    "skip_waiting": "そのまま（片方が like して、相手の返事待ち）",
    "skip_not_higher": "そのまま（似ている度合いが上がっていない）",
    "skip_limit": f"作らない（新規が上限の{MAX_NEW_PAIRS}人に達した）",
}


def save_one_pair(transaction, me, other, new_post_id, new_post, cand, other_data, can_add_new, now) -> str:
    """1組のペアについて、確かめてから書き込む。

    トランザクション（途中でほかの書き込みが割り込めない、ひとまとまりの処理）の中で動く。
    「返事があるか確かめる」と「ペアを書き換える・返事を消す」の間に、
    ほかの人の返事が割り込んで上書きしてしまう問題を防ぐ（ゆうきの指摘①）。
    途中で割り込まれたら、Firestore がこの関数を最初からやり直す。
    """
    pair_ref = db.collection("candidates").document(make_pair_id(me, other))
    like_refs = [
        db.collection("likes").document(f"{me}_{other}"),
        db.collection("likes").document(f"{other}_{me}"),
    ]

    # 1. 読む（トランザクションでは、書く前に全部読む決まり）
    pair_doc = pair_ref.get(transaction=transaction)
    pair = pair_doc.to_dict() if pair_doc.exists else None
    answers = []
    last_pass_at = None   # いちばん新しい pass の日時
    for ref in like_refs:
        like_doc = ref.get(transaction=transaction)
        if not like_doc.exists:
            answers.append(None)
            continue
        like = like_doc.to_dict()
        answers.append(like.get("answer"))
        if like.get("answer") == "pass":
            # 日時が欠けた古いデータは「今」pass したことにする（すぐには出し直さない、安全なほう）
            passed_at = like.get("created_at") or now
            if last_pass_at is None or passed_at > last_pass_at:
                last_pass_at = passed_at

    # 2. どうするか決める
    action = decide(pair, answers, cand["common_tags"], float(cand["similarity"]), now, last_pass_at)
    if action in ("new", "resurface") and not can_add_new:
        return "skip_limit"   # 新しく画面に出る人は、1回の投稿で上限まで
    if action not in ("new", "resurface", "update"):
        return action

    # 3. 書く。pass したタグ（passed_tags）は消さずに残す
    transaction.set(pair_ref, {
        "user_ids": sorted([me, other]),
        "similarity": float(cand["similarity"]),
        "common_tags": cand["common_tags"],
        "posts": {
            me: {
                "post_id": new_post_id,
                "text": new_post["text"],
                "created_at": new_post["created_at"],
            },
            other: {
                "post_id": cand["post_id"],
                "text": other_data["text"],
                "created_at": other_data["created_at"],
            },
        },
        "passed_tags": pair.get("passed_tags", {}) if pair else {},
    })
    if action == "resurface":
        # ④ 出し直すときは、2人の返事を消して、2人ともやり直してもらう
        for ref in like_refs:
            transaction.delete(ref)
    return action


def save_candidates(new_post_id: str, new_post: dict, candidates: list[dict]) -> list[str]:
    """④から届いた候補を candidates に保存する（F4-2・F4-3・F4-4）。

    渡すもの
      new_post_id : 今回保存した投稿のID
      new_post    : 今回保存した投稿（user_id・text・created_at を使う）
      candidates  : ④から届いた候補のリスト（類似度の高い順）。
                    1件は {"user_id", "post_id", "similarity", "common_tags"}
    返すもの
      候補ごとに何をしたかの記録（確認用）
    """
    me = new_post["user_id"]
    added = 0            # 今回新しく作った・出し直したペアの数
    log = []
    now = datetime.now(timezone.utc)

    for cand in candidates:                      # 類似度の高い順に1件ずつ
        other = cand["user_id"]
        pair_id = make_pair_id(me, other)

        # 相手の投稿の本文と投稿日を posts から取ってくる（投稿はあとから変わらないので、トランザクションの外で読む）
        other_post = db.collection("posts").document(cand["post_id"]).get()
        if not other_post.exists:
            log.append(f"{pair_id}: 作らない（相手の投稿 {cand['post_id']} が見つからない）")
            continue

        # 1組ずつトランザクションで確かめて書き込む
        run = firestore.transactional(save_one_pair)
        action = run(db.transaction(), me, other, new_post_id, new_post, cand,
                     other_post.to_dict(), added < MAX_NEW_PAIRS, now)

        if action == "new":
            added += 1
            log.append(f"{pair_id}: 新規作成（{added}人目）")
        elif action == "resurface":
            added += 1
            log.append(f"{pair_id}: 出し直し（新しい話題。返事を消した。{added}人目）")
        elif action == "update":
            log.append(f"{pair_id}: 更新（より似ている投稿に変えた）")
        else:
            log.append(f"{pair_id}: {SKIP_MESSAGES[action]}")

    return log


def save_answer_in_transaction(transaction, from_user_id, to_user_id, answer, now) -> str:
    """返事を1件保存する。pass なら、同時にそのペアの共通タグを「pass したタグ」として覚える（F4-4）。

    「返事の保存」と「タグの記録」を1つのトランザクションにまとめる。
    別々にすると、その間に投稿が入ったとき「pass はあるのにタグを覚えていない」状態が見えて、
    同じ話題なのに出し直してしまうため（PR #17 のレビューで直した）。
    返すもの："ok"・"no_pair"（候補のペアがない）・"already"（もう返事している）
    """
    pair_ref = db.collection("candidates").document(make_pair_id(from_user_id, to_user_id))
    like_ref = db.collection("likes").document(f"{from_user_id}_{to_user_id}")

    # 1. 読む（書く前に全部読む）
    pair_doc = pair_ref.get(transaction=transaction)
    if not pair_doc.exists:
        return "no_pair"               # 候補になっていない相手には返事できない
    if "posts" not in pair_doc.to_dict():
        return "no_pair"               # メモだけのペア（投稿の削除で中身が消えた）にも返事できない（12/18 追加）
    if like_ref.get(transaction=transaction).exists:
        return "already"               # 同じ相手への2回目の返事
    # 相手がもう自分を pass していたら、候補ではないので返事できない（12/18 レビュー②）。
    # 候補一覧では相手が pass したペアを出さないが、古い画面から押されたときのため。
    # 読んでから書くまでに相手の pass が届いたら、Firestore がこの処理をやり直させる
    other_like = db.collection("likes").document(f"{to_user_id}_{from_user_id}").get(transaction=transaction)
    if other_like.exists and other_like.to_dict().get("answer") == "pass":
        return "no_pair"

    # 2. 書く：返事を保存する（create は「まだないときだけ作る」）
    transaction.create(like_ref, {
        "from_user_id": from_user_id,
        "to_user_id": to_user_id,
        "answer": answer,
        "created_at": now,
    })

    # 3. pass なら、今の共通タグを覚える。前に覚えたタグは消さずにためていき、同じタグなら日時を新しくする
    if answer == "pass":
        pair = pair_doc.to_dict()
        passed = dict(pair.get("passed_tags", {}))
        for tag in pair.get("common_tags", []):   # 共通タグが空なら、何も覚えない（ルール②）
            passed[tag] = now
        transaction.update(pair_ref, {"passed_tags": passed})
    return "ok"


def save_answer(from_user_id: str, to_user_id: str, answer: str, now: datetime) -> str:
    """save_answer_in_transaction をトランザクションで動かす。
    2人が同時に同じ返事を送っても、Firestore がやり直させるので、2つ目は "already" になる"""
    run = firestore.transactional(save_answer_in_transaction)
    return run(db.transaction(), from_user_id, to_user_id, answer, now)


def clean_up_one_pair(transaction, pair_ref, user_id: str, post_id: str) -> str:
    """消した投稿（post_id）を使っている1組のペアを片付ける（B、12/18 追加）。

    トランザクションの中で、ペアと2人の返事を読み直してから決める。
    削除と同時に返事や投稿が届いても、状態がちぐはぐにならないようにするため。
    返すもの：何をしたか（確認用）
    """
    # 1. 読む（書く前に全部読む決まり）
    pair_doc = pair_ref.get(transaction=transaction)
    if not pair_doc.exists:
        return "なにもしない（ペアがもうない）"
    pair = pair_doc.to_dict()
    used = ((pair.get("posts") or {}).get(user_id) or {}).get("post_id")
    if used != post_id:
        return "なにもしない（すき間に別の投稿で書き換わった）"
    other = [uid for uid in pair["user_ids"] if uid != user_id][0]
    like_refs = [
        db.collection("likes").document(f"{user_id}_{other}"),
        db.collection("likes").document(f"{other}_{user_id}"),
    ]
    answers = []
    for ref in like_refs:
        like_doc = ref.get(transaction=transaction)
        answers.append(like_doc.to_dict().get("answer") if like_doc.exists else None)

    # 2. マッチ成立・だれかが pass しているペアは残す
    #    （マッチ画面は投稿を使わない。pass したペアはだれの候補画面にも出ず、パスのメモを守れる）
    if answers == ["like", "like"]:
        return "残す（マッチ成立）"
    if "pass" in answers:
        return "残す（pass あり）"

    # 3. それ以外（2人とも未回答／片方だけ like）は、返事を消す
    for ref in like_refs:
        transaction.delete(ref)        # ない返事を消そうとしても、エラーにはならない
    # 4. パスのメモがあれば、メモだけのペアにする（7日以内にパスした話題で、また出ないように）。
    #    メモがなければ、ペアごと消す
    if pair.get("passed_tags"):
        transaction.set(pair_ref, {
            "user_ids": pair["user_ids"],
            "passed_tags": pair["passed_tags"],
        })
        return "メモだけのペアにした"
    transaction.delete(pair_ref)
    return "ペアを消した"


def clean_up_pairs_after_delete(user_id: str, post_id: str) -> list[str]:
    """消した投稿を使っている候補ペアを探して、1組ずつ片付ける（B、12/18 追加）。
    返すもの：ペアごとに何をしたかの記録（確認用）"""
    pairs = db.collection("candidates").where(
        filter=firestore.FieldFilter("user_ids", "array_contains", user_id)
    ).stream()
    log = []
    for doc in pairs:
        used = ((doc.to_dict().get("posts") or {}).get(user_id) or {}).get("post_id")
        if used != post_id:
            continue                   # 消した投稿を使っていないペアは、そのまま
        run = firestore.transactional(clean_up_one_pair)
        action = run(db.transaction(), doc.reference, user_id, post_id)
        log.append(f"{doc.id}: {action}")
    return log
