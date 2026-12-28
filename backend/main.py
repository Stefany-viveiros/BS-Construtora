import os
from datetime import datetime

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import engine
from database_migrations import migrate_schema
from models import Base
from routes.auth import router as auth_router
from routes.orcamentos import router as orcamentos_router


load_dotenv()
Base.metadata.create_all(bind=engine)
migrate_schema()

app = FastAPI(
    title="BS Construtora API",
    version="1.1.0",
    description="API REST do site institucional da BS Construtora",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:5173")],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "BS Construtora API",
        "time": datetime.now().isoformat(),
    }


@app.get("/api/servicos")
def servicos():
    return {
        "items": [
            "Construção residencial",
            "Reformas",
            "Clínicas odontológicas",
            "Obras comerciais",
            "Transformação de espaços",
        ]
    }


app.include_router(auth_router)
app.include_router(orcamentos_router)
