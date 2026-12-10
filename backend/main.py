from fastapi import FastAPI
from pydantic import BaseModel

from post_tags import extract_tags

app = FastAPI()


class CandidateTagsRequest(BaseModel):
    post: str
    candidates: dict[str, str]


class CandidateTagsResponse(BaseModel):
    common_tags: dict[str, list[str]]


@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/api/candidate-tags")
def candidate_tags(request: CandidateTagsRequest) -> CandidateTagsResponse:
    current_tags = extract_tags(request.post)
    common_tags: dict[str, list[str]] = {}
    for user_id, post in request.candidates.items():
        tags = set(extract_tags(post))
        common_tags[user_id] = [tag for tag in current_tags if tag in tags]

    return CandidateTagsResponse(common_tags=common_tags)
