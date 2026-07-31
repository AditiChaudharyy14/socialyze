from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401 - registers model tables on Base.metadata
from app.database import Base, engine
from app.routers import analytics, auth, connect, insights, instagram, ml

app = FastAPI()

Base.metadata.create_all(bind=engine)

app.include_router(auth.router)
app.include_router(connect.router)
app.include_router(instagram.router)
app.include_router(analytics.router)
app.include_router(insights.router)
app.include_router(ml.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}
