from fastapi import FastAPI
from pydantic import BaseModel
from db import db
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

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