from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel ,Field

from candidate_store import save_candidates
from db import db
from matching_logic import analyze_and_match, load_model   # ④（橋本さん）の本物のAI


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
    text: str = Field(min_length=1)   # 1文字以上。空なら422


class PostResponse(BaseModel):    # 画面に返す形
    post_id: str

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
    
    # 2. 他の人の過去の投稿を読む
    other_posts = []
    for doc in db.collection("posts").stream():
        data = doc.to_dict()
        if data["user_id"] == body.user_id:
            continue                      # 本人の投稿は比べないので飛ばす
        other_posts.append({
            "post_id": doc.id,
            "user_id": data["user_id"],
            "tags": data["tags"],
            "vector": data["vector"],
        })
    # 3. ④に渡して、tags と vector を受け取る
    result = analyze_and_match(body.user_id, body.text, other_posts)

    # 4. posts に保存する（IDはFirestoreの自動ID）
    new_post = {
        "user_id": body.user_id,
        "text": body.text,
        "tags": result["tags"],
        "vector": [float(x) for x in result["vector"]],   # 普通の数値のリストにする
        "created_at": datetime.now(timezone.utc),         # 今の時刻（世界標準時）
    }
    _, post_ref = db.collection("posts").add(new_post)

    # 5・6. 候補を絞って candidates に保存する（F4-3・F4-2）
    log = save_candidates(post_ref.id, new_post, result["candidates"])

    return {"post_id": post_ref.id}