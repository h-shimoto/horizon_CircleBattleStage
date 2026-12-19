import asyncio
import math
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from firebase_admin import firestore
from google.api_core.exceptions import AlreadyExists   # create() で「もうある」ときに起きるエラー
from pydantic import BaseModel, Field, field_validator

from candidate_store import clean_up_pairs_after_delete, save_answer, save_candidates
from db import db
# ④（橋本さん）の本物のAI。
# 「分析する」と「候補を探す」を別々に呼べるように、2つの関数を使う（投稿を先に保存するため）
from matching_logic import DEMO_THRESHOLD, analyze_post, find_candidates, load_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_model()    # 受付を始める前に、AIのモデルを1回だけ読み込む
    yield           # ここでAPIが動いている。止めるとこの下に戻ってくる


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # 画面を開いているURL
    allow_methods=["*"],
    allow_headers=["*"],
)

class User(BaseModel):
    id: str
    name: str
    grade: int

class PostRequest(BaseModel):     # 画面から受け取る形
    user_id: str
    text: str = Field(min_length=1, max_length=140)   # 1〜140文字。空や141文字以上なら422

    @field_validator("text")
    @classmethod
    def text_is_not_blank(cls, value: str) -> str:
        # 空白（スペース・改行）だけの本文も、空と同じ扱いにして 422 にする。
        # 空白だけの投稿が候補に入ると、画面が候補一覧ごとエラーにするため。
        # 画面は空白を除いてから送るので、ふだんの使い方には影響しない
        if not value.strip():
            raise ValueError("本文が空白だけです")
        return value


class PostResponse(BaseModel):    # 画面に返す形
    post_id: str


class PostItem(BaseModel):        # 投稿1件（候補の「自分の投稿」で使う）
    post_id: str
    text: str
    created_at: datetime


class MyPostItem(PostItem):       # 過去投稿一覧（GET /posts）に返す1件。タグも返す
    tags: list[str]


class Candidate(BaseModel):       # 候補画面に返す1人分
    user_id: str                  # 相手のID（返事を送るときに使う）
    name: str
    grade: int
    common_tags: list[str]
    text: str                     # 相手のつぶやき
    created_at: datetime          # 相手のつぶやきの投稿日時
    my_post: PostItem             # 候補になったきっかけの、自分のつぶやき（12/18 追加）


class LikeRequest(BaseModel):     # 返事として受け取る形
    from_user_id: str             # 返事をした人（操作中のユーザー）
    to_user_id: str               # 返事をされた人（候補の相手）
    answer: Literal["like", "pass"]   # like=話してみたい / pass=今回はパス。それ以外は422


class LikeResponse(BaseModel):
    like_id: str


class SentLike(BaseModel):        # 「いいねした人」の一覧に返す1人分
    user_id: str                  # 相手のID
    name: str
    liked_at: datetime            # 自分が「話してみたい」を押した日時


class Match(BaseModel):           # マッチ一覧に返す1人分
    user_id: str
    name: str
    contact: str                  # 連絡先（マッチが成立した相手にだけ見せる）
    is_new: bool                  # まだマッチ一覧で見ていない相手なら True（バッジの人数と「NEW」に使う）


# 「/」が入っていたら 422 で断る（Firestore のIDに「/」は使えないため）
UserId = Annotated[str, Field(pattern=r"^[^/]+$")]


class MatchesSeenRequest(BaseModel):   # 「マッチ一覧で見た」として受け取る形
    user_id: UserId                    # 見た人（操作中のユーザー）
    match_user_ids: list[UserId] = Field(max_length=100)   # 画面に出した相手。画面に出していない相手は入れない


def is_valid_vector(vector) -> bool:
    """AIが作った vector が、比べるのに使える形なら True"""
    # 384個の数でなければだめ（multilingual-e5-small の出力の数）
    if not isinstance(vector, list) or len(vector) != 384:
        return False
    for x in vector:
        # True/False は数として扱わない。数でないもの、NaN（数でない値）、無限大はだめ
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            return False
    # 全部0だと「向き」がないので、似ている度合いを計算できない
    return any(x != 0 for x in vector)


def complete_post(post) -> dict | None:
    """ペアに書き写した投稿1件が、post_id・text・created_at の全部そろった形なら、その3つを返す。
    1つでも欠けている（text が空白だけも含む）なら None を返す（12/18 追加）"""
    if not isinstance(post, dict):
        return None
    post_id = post.get("post_id")
    text = post.get("text")
    created_at = post.get("created_at")
    if not isinstance(post_id, str) or not post_id:
        return None
    if not isinstance(text, str) or not text.strip():
        return None
    if created_at is None:
        return None
    return {"post_id": post_id, "text": text, "created_at": created_at}


@app.get("/")
def health():
    return{"status":"ok"}

@app.get("/users", response_model=list[User])
def get_users():
    users = []
    for doc in db.collection("users").stream():   # users を1件ずつ取り出す
        data = doc.to_dict()                       # 中身を辞書にする（IDは入っていない）
        users.append({
            "id": doc.id,                          # IDは doc.id から自分で足す
            "name": data["name"],
            "grade": data["grade"],
        })
    return users

@app.post("/posts", status_code=201, response_model=PostResponse)
def create_post(body: PostRequest):
    # 1. 投稿者がいるか確かめる
    user_doc = db.collection("users").document(body.user_id).get()
    if not user_doc.exists:
        raise HTTPException(status_code=404, detail="ユーザーが見つかりません")
    
    # 2. ④に本文を渡して、tags と vector を受け取る（分析だけ。候補探しはあとで）
    #    ④は、おかしなベクトルができたとき ValueError（値がおかしいというエラー）を出す。
    #    そのときは投稿を保存せずに 500 を返す（12/15 ゆうきから依頼）
    try:
        analysis = analyze_post(load_model(), body.text)
    except ValueError:
        raise HTTPException(status_code=500, detail="投稿の分析に失敗しました")

    # 2-2. AIの答え（vector）が正しい形か、保存する前に確かめる（④側でも確かめるが、念のため③でも確かめる）。
    #      おかしな vector を保存すると、保存したあとの候補探しでエラーになり、
    #      「エラーなのに投稿だけ残る」状態になるので、ここで止める
    if not is_valid_vector(analysis["vector"]):
        raise HTTPException(status_code=500, detail="投稿の分析に失敗しました")

    # 3. 先に posts に保存する（IDはFirestoreの自動ID）
    #    2人が同時に投稿しても、あとから過去の投稿を読んだほうには、
    #    もう一方の投稿が必ず見える。だから「読む」より先に「保存する」。
    new_post = {
        "user_id": body.user_id,
        "text": body.text,
        "tags": analysis["tags"],
        "vector": [float(x) for x in analysis["vector"]],   # 普通の数値のリストにする
        "created_at": datetime.now(timezone.utc),           # 今の時刻（世界標準時）
    }
    _, post_ref = db.collection("posts").add(new_post)

    # 4. 他の人の過去の投稿を読む
    other_posts = []
    for doc in db.collection("posts").stream():
        data = doc.to_dict()
        # .get() は、項目がなくてもエラーにならず None（なし）を返す読み方
        post_user_id = data.get("user_id")
        tags = data.get("tags")
        vector = data.get("vector")
        text = data.get("text")
        created_at = data.get("created_at")

        # 項目が欠けた投稿（コンソールで手で作ったものなど）は、エラーで止まらないように飛ばす。
        # text と created_at は、候補ペアに相手の投稿として書き写すので、これも欠けていたら飛ばす
        if None in (post_user_id, tags, vector, text, created_at):
            print("項目が欠けた投稿を飛ばしました:", doc.id)   # 本文は出さず、IDだけ出す
            continue
        if post_user_id == body.user_id:
            continue                      # 本人の投稿（今保存したものも含む）は比べないので飛ばす
        if data.get("deleting"):
            continue                      # 削除中の投稿は、候補探しに使わない（12/18 レビュー①）
        other_posts.append({
            "post_id": doc.id,
            "user_id": post_user_id,
            "tags": tags,
            "vector": vector,
        })

    # 5. ④に渡して、似ている人（基準値以上）を類似度の高い順に受け取る
    candidates = find_candidates(new_post, other_posts, threshold=DEMO_THRESHOLD)

    # 6・7. 候補を絞って candidates に保存する（F4-3・F4-2）
    log = save_candidates(post_ref.id, new_post, candidates)

    return {"post_id": post_ref.id}


@app.get("/posts", response_model=list[MyPostItem])
def get_posts(user_id: str = Query(pattern=r"^[^/]+$")):
    """A：自分の過去の投稿を、新しい順に返す（12/18 追加）。vector は返さない"""
    # user_id に「/」が入っていたら 422（Firestore のIDに「/」は使えないため。GET /matches と同じ）
    # 1. ユーザーがいるか確かめる
    if not db.collection("users").document(user_id).get().exists:
        raise HTTPException(status_code=404, detail="ユーザーが見つかりません")

    # 2. その人の投稿だけを取り出す
    my_posts = db.collection("posts").where(
        filter=firestore.FieldFilter("user_id", "==", user_id)
    ).stream()

    result = []
    for doc in my_posts:
        data = doc.to_dict()
        text = data.get("text")
        tags = data.get("tags")
        created_at = data.get("created_at")
        # 項目が欠けた投稿は飛ばす（POST /posts と同じ考え方）
        if not isinstance(text, str) or not text.strip() or not isinstance(tags, list) or created_at is None:
            print("項目が欠けた投稿を飛ばしました:", doc.id)
            continue
        result.append({"post_id": doc.id, "text": text, "tags": tags, "created_at": created_at})

    # 3. 新しい順に並べる。Firestore で「条件＋並べ替え」をすると複合インデックスの設定が要るので、Python で並べる
    result.sort(key=lambda p: p["created_at"], reverse=True)
    return result


@app.delete("/posts/{post_id}", status_code=204)
def delete_post(post_id: str, user_id: str = Query(pattern=r"^[^/]+$")):
    """B：本人の投稿を消し、その投稿を使っている候補ペアを片付ける（12/18 追加）"""
    # 1. ユーザーと投稿があるか、本人の投稿かを確かめる
    if not db.collection("users").document(user_id).get().exists:
        raise HTTPException(status_code=404, detail="ユーザーが見つかりません")
    post_ref = db.collection("posts").document(post_id)
    post_doc = post_ref.get()
    if not post_doc.exists:
        raise HTTPException(status_code=404, detail="投稿が見つかりません")
    if post_doc.to_dict().get("user_id") != user_id:
        # 画面のまちがいで他人の投稿を消さないための確認（ログインがないので、悪意のある操作は防げない）
        raise HTTPException(status_code=403, detail="本人の投稿だけ削除できます")

    # 2. まず「削除中」の印をつける（投稿はまだ消さない）。
    #    印のついた投稿は、ほかの人の候補探し（POST /posts）に使わないので、
    #    片付けのすき間に、消す途中の投稿で新しいペアができることはない。
    #    投稿は最後まで残るので、3 の途中でエラーが起きても、もう一度削除すればやり直せる（12/18 レビュー①）
    post_ref.update({"deleting": True})

    # 3. 消す投稿を使っている候補ペアを、1組ずつトランザクションで片付ける（candidate_store）
    log = clean_up_pairs_after_delete(user_id, post_id)
    for line in log:
        print("削除のあとの片付け:", line)

    # 4. 片付けが全部終わってから、投稿を消す
    post_ref.delete()

    return Response(status_code=204)   # 204 は「うまくいった。返す中身はない」


def find_unanswered(user_id: str) -> list[dict]:
    """自分がまだ返事していない相手を全部集める。
    候補一覧（GET /candidates）と、いいねされた一覧（GET /likes/received）の両方で使う"""
    # 1. 操作中のユーザーがいるか確かめる
    if not db.collection("users").document(user_id).get().exists:
        raise HTTPException(status_code=404, detail="ユーザーが見つかりません")

    # 2. 自分を含むペアを取り出す
    pairs = db.collection("candidates").where(
        filter=firestore.FieldFilter("user_ids", "array_contains", user_id)
    ).stream()

    # 返事は1組ずつ読まずに、自分がした返事と自分に届いた返事をまとめて読む（12/19 変更。候補が多いと遅くなるため）
    likes = db.collection("likes")
    my_replies = likes.where(filter=firestore.FieldFilter("from_user_id", "==", user_id)).stream()
    answered = {doc.to_dict().get("to_user_id") for doc in my_replies}   # 自分がもう返事した相手
    other_replies = likes.where(filter=firestore.FieldFilter("to_user_id", "==", user_id)).stream()
    received = {}                                                        # {相手のID: 自分に届いた返事}
    for doc in other_replies:
        reply = doc.to_dict()
        received[reply.get("from_user_id")] = reply

    result = []
    for doc in pairs:
        pair = doc.to_dict()
        other = [uid for uid in pair["user_ids"] if uid != user_id][0]   # 相手のID

        # 3. 2人の投稿のどれかの項目が欠けたペアは除く（12/18 追加）。
        #    投稿の削除でできる「メモだけのペア」（posts がない）も、ここで除かれる。
        #    画面は my_post の項目が1つでも欠けると候補一覧ごとエラーにするので、返す前に確かめる
        posts = pair.get("posts") or {}
        my_post = complete_post(posts.get(user_id))
        other_post = complete_post(posts.get(other))
        if my_post is None or other_post is None:
            continue

        # 4. 自分がもう返事した相手は除く
        if other in answered:
            continue
        # 5. 相手が自分を pass していたら除く（12/18 追加。D：パスされた側の画面からも消す）
        other_reply = received.get(other, {})
        if other_reply.get("answer") == "pass":
            continue

        result.append({
            "user_id": other,
            "common_tags": pair.get("common_tags", []),
            "text": other_post["text"],
            "created_at": other_post["created_at"],
            "my_post": my_post,                  # 自分の投稿（12/18 追加）
            "similarity": pair.get("similarity", 0),   # 並べ替えにだけ使う（画面には返さない）
            # 次の2つは、どちらの一覧に出すかと並べ替えに使う（画面には返さない）
            "liked_me": other_reply.get("answer") == "like",
            "liked_at": other_reply.get("created_at"),
        })

    # 6. 残った相手の名前・学年を、users からまとめて取ってくる（いない人は除く）
    refs = [db.collection("users").document(row["user_id"]) for row in result]
    others = {doc.id: doc.to_dict() for doc in db.get_all(refs) if doc.exists} if refs else {}
    result = [row for row in result if row["user_id"] in others]
    for row in result:
        row["name"] = others[row["user_id"]]["name"]
        row["grade"] = others[row["user_id"]]["grade"]
    return result


@app.get("/candidates", response_model=list[Candidate])
def get_candidates(user_id: str):
    # 自分に「話してみたい」を押した人は、いいねされた一覧にだけ出す（12/19 変更）
    result = [c for c in find_unanswered(user_id) if not c["liked_me"]]
    # 似ている順に並べる
    result.sort(key=lambda c: c["similarity"], reverse=True)
    return result


@app.get("/likes/received", response_model=list[Candidate])
def get_received_likes(user_id: str = Query(pattern=r"^[^/]+$")):
    """自分に「話してみたい」を押した人のうち、自分がまだ返事していない人を返す（12/19 追加）。
    返す形は GET /candidates と同じ。返事は今までどおり POST /likes で送る"""
    result = [c for c in find_unanswered(user_id) if c["liked_me"]]
    # 押された時刻が新しい順に並べる（時刻がない古いデータは最後にする）
    result.sort(key=lambda c: c["liked_at"].timestamp() if c["liked_at"] else 0, reverse=True)
    return result


STREAM_PING_SECONDS = 15      # 変化がないときに、空の合図を送る間隔（切れたことに気づくため）
STREAM_GATHER_SECONDS = 0.3   # 続けて起きた変化を、1回の知らせにまとめるために待つ時間


async def watch_candidates(user_id: str):
    """候補一覧に関係するデータを Firestore で見張り、変わるたびに画面へ「変わったよ」と送る。
    中身は送らない。画面は知らせを受けて GET /candidates を呼び直す"""
    loop = asyncio.get_running_loop()
    changed = asyncio.Event()     # 「変わった」の旗。立っていたら画面に知らせる

    candidates = db.collection("candidates")
    likes = db.collection("likes")
    queries = [
        # 自分を含むペア（新しい候補、内容の更新、投稿の削除）
        candidates.where(filter=firestore.FieldFilter("user_ids", "array_contains", user_id)),
        # 自分が送った返事（別のタブで返事したとき）
        likes.where(filter=firestore.FieldFilter("from_user_id", "==", user_id)),
        # 自分に届いた返事（共通タグが空のパスでは、ペアの中身が変わらないため）
        likes.where(filter=firestore.FieldFilter("to_user_id", "==", user_id)),
    ]

    def on_change(docs, changes, read_time):
        # Firestore はこの関数を別のスレッドで呼ぶ。旗は直接さわらず、API のスレッドに立ててもらう
        try:
            loop.call_soon_threadsafe(changed.set)
        except RuntimeError:
            pass    # API を止めている途中。もう知らせる相手がいない

    watches = []
    try:
        # 見張りを始めると、変化がなくても最初に1回ずつ呼ばれる。
        # その知らせで画面が取り直すので、つなぐ前や切れていた間の変化も逃さない
        for query in queries:
            watches.append(query.on_snapshot(on_change))

        yield "retry: 3000\n\n"    # 切れたら3秒後につなぎ直してもらう
        while True:
            try:
                await asyncio.wait_for(changed.wait(), timeout=STREAM_PING_SECONDS)
            except asyncio.TimeoutError:
                if not all(watch.is_active for watch in watches):
                    return                   # 見張りが止まっていたら終わる。画面がつなぎ直す
                yield ": ping\n\n"          # 「:」で始まる行は、画面では無視される
                continue
            await asyncio.sleep(STREAM_GATHER_SECONDS)
            changed.clear()                  # 送る前に旗を下ろす（送っている間の変化を逃さない）
            yield "data: changed\n\n"
    finally:
        # 画面が閉じたら必ず見張りをやめる。時間がかかっても API が止まらないように、別のスレッドで行う
        for watch in watches:
            loop.run_in_executor(None, watch.unsubscribe)


@app.get("/candidates/stream")
def stream_candidates(user_id: str = Query(pattern=r"^[^/]+$")):
    # つなぐ前に、ユーザーがいるか確かめる
    if not db.collection("users").document(user_id).get().exists:
        raise HTTPException(status_code=404, detail="ユーザーが見つかりません")
    # SSE（Server-Sent Events）：つないだままにして、サーバーから画面へ知らせを送る形
    return StreamingResponse(
        watch_candidates(user_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},   # 知らせを途中でためこまない
    )


@app.post("/likes", status_code=201, response_model=LikeResponse)
def create_like(body: LikeRequest):
    # 1つのトランザクションで、次をまとめて行う（candidate_store.save_answer）
    #   1. 候補のペアか確かめる（候補になっていない相手には返事できない）
    #   2. 同じ相手への2回目の返事でないか確かめる
    #   3. likes に保存する（IDは「自分のID_相手のID」）
    #   4. pass なら、そのペアの今の共通タグを「pass したタグ」として覚える（F4-4）
    #   同時に2回届いても、Firestore が片方をやり直させるので、二重には保存されない
    like_id = f"{body.from_user_id}_{body.to_user_id}"
    try:
        result = save_answer(body.from_user_id, body.to_user_id, body.answer, datetime.now(timezone.utc))
    except AlreadyExists:
        result = "already"   # 念のため：保存の瞬間に「もうある」と言われたときも2回目として扱う

    if result == "no_pair":
        raise HTTPException(status_code=404, detail="候補のペアが見つかりません")
    if result == "already":
        raise HTTPException(status_code=409, detail="すでに返事をしています")
    return {"like_id": like_id}


# 返事の日時が分からない古いデータは、いちばん古いものとして扱う（一覧では最後に並ぶ）
OLDEST = datetime.min.replace(tzinfo=timezone.utc)


def get_matched_at(user_a: str, user_b: str) -> datetime | None:
    """F7：2人がお互いに「話してみたい」（like）を選んでいれば、マッチした日時を返す。
    成立していなければ None を返す"""
    answered_at = []
    # 「A→B」と「B→A」の2つの向きを、同じ処理で順番に確かめる
    for from_id, to_id in [(user_a, user_b), (user_b, user_a)]:
        like_doc = db.collection("likes").document(f"{from_id}_{to_id}").get()
        # 返事がない、または like 以外（pass や、answer が欠けた古いデータ）なら、その時点で不成立
        if not like_doc.exists or like_doc.to_dict().get("answer") != "like":
            return None
        created_at = like_doc.to_dict().get("created_at")
        answered_at.append(created_at if isinstance(created_at, datetime) else OLDEST)
    # 2つの向きがどちらも like だったときだけ、ここまで来る。
    # どちらか片方でも日時が分からなければ、マッチした日時も分からないので、いちばん古い扱いにする
    if OLDEST in answered_at:
        return OLDEST
    # あとから返事したほうの日時が、マッチした日時になる
    return max(answered_at)


@app.get("/matches", response_model=list[Match])
def get_matches(user_id: str = Query(pattern=r"^[^/]+$")):
    # user_id に「/」が入っていたら 422 で断る（Firestore のIDに「/」は使えないため。りゅうとの版から取り入れた）
    # 1. 操作中のユーザーがいるか確かめる
    if not db.collection("users").document(user_id).get().exists:
        raise HTTPException(status_code=404, detail="ユーザーが見つかりません")

    # 2. 自分が返事をした相手を取り出す（like も pass も。成立かどうかは次で確かめる）
    my_likes = db.collection("likes").where(
        filter=firestore.FieldFilter("from_user_id", "==", user_id)
    ).stream()

    result = []
    for doc in my_likes:
        my_like = doc.to_dict()
        other = my_like.get("to_user_id")
        if other is None:
            continue                      # 項目が欠けた古いデータは飛ばす

        # 3. マッチが成立していない相手は除く（F7）
        matched_at = get_matched_at(user_id, other)
        if matched_at is None:
            continue

        # 4. 相手の名前と連絡先を users から取ってくる
        other_doc = db.collection("users").document(other).get()
        if not other_doc.exists:
            continue
        other_user = other_doc.to_dict()
        # 名前か連絡先がない人は出さない（画面は連絡先が空だとエラーにするため。りゅうとの版から取り入れた）
        if not other_user.get("name") or not other_user.get("contact"):
            continue
        result.append({
            "user_id": other,
            "name": other_user["name"],
            "contact": other_user["contact"],
            # 自分の返事に「見た」の印がなければ、まだ見ていないマッチ
            "is_new": my_like.get("match_seen") is not True,
            "matched_at": matched_at,   # 並べ替えにだけ使う（画面には返さない）
        })

    # 5. マッチが新しい順に並べる
    result.sort(key=lambda m: m["matched_at"], reverse=True)
    return result


@app.get("/likes/sent", response_model=list[SentLike])
def get_sent_likes(user_id: str = Query(pattern=r"^[^/]+$")):
    """自分が「話してみたい」を押して、返事を待っている人を、押した日時の新しい順に返す（12/19 追加）。

    相手が返事をしたら（マッチでもパスでも）すぐ消える。返事がない間は、ずっと残る"""
    # 1. 操作中のユーザーがいるか確かめる
    if not db.collection("users").document(user_id).get().exists:
        raise HTTPException(status_code=404, detail="ユーザーが見つかりません")

    # 2. 自分がした返事を取り出す
    my_likes = db.collection("likes").where(
        filter=firestore.FieldFilter("from_user_id", "==", user_id)
    ).stream()

    result = []
    for doc in my_likes:
        my_like = doc.to_dict()
        other = my_like.get("to_user_id")
        liked_at = my_like.get("created_at")
        # 3. パスした相手と、項目が欠けた古いデータは除く
        if my_like.get("answer") != "like" or other is None or not isinstance(liked_at, datetime):
            continue
        # 4. 相手がもう返事をしていたら除く（マッチした人はマッチ一覧に出る）
        if db.collection("likes").document(f"{other}_{user_id}").get().exists:
            continue

        # 5. 相手の名前を users から取ってくる（連絡先は返さない）
        other_doc = db.collection("users").document(other).get()
        if not other_doc.exists or not other_doc.to_dict().get("name"):
            continue
        result.append({"user_id": other, "name": other_doc.to_dict()["name"], "liked_at": liked_at})

    # 6. 押した日時が新しい順に並べる
    result.sort(key=lambda sent: sent["liked_at"], reverse=True)
    return result


@app.post("/matches/seen", status_code=204)
def mark_matches_seen(body: MatchesSeenRequest):
    """マッチ一覧で見た相手に「見た」の印をつける（バッジを消すため）。

    印は自分の返事（likes の「自分_相手」）につける。相手の返事には触らないので、
    自分が見ても、相手のバッジは消えない。同じ相手に何回送っても結果は同じ"""
    # 1. 操作中のユーザーがいるか確かめる
    if not db.collection("users").document(body.user_id).get().exists:
        raise HTTPException(status_code=404, detail="ユーザーが見つかりません")

    for other in set(body.match_user_ids):      # set で同じ相手の重なりをなくす
        like_ref = db.collection("likes").document(f"{body.user_id}_{other}")
        my_like = like_ref.get()
        # 2. 返事がない相手と、もう印がある相手は飛ばす（むだな書き込みをしない）
        if not my_like.exists or my_like.to_dict().get("match_seen") is True:
            continue
        # 3. マッチが成立している相手にだけ印をつける。
        #    成立する前につけると、あとで成立したときにバッジが出なくなるため
        if get_matched_at(body.user_id, other) is None:
            continue
        # 4. update は、ほかの項目（返事や日時）を残したまま、この項目だけを書く
        like_ref.update({"match_seen": True})

    return Response(status_code=204)
