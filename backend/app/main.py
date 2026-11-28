from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from app.database.db import Base, engine, IS_SQLITE
from app.models.user import User
from app.models.project import Project
from app.models.task import Task
from app.api.projects import router as project_router
from app.api.tasks import router as task_router
from app.api.ai import router as ai_router
from app.api.auth import router as auth_router

Base.metadata.create_all(bind=engine)


def _drop_unique_project_title():
    """Old databases have UNIQUE(title) on projects, so two users (or a re-added
    title) hit an IntegrityError -> 500. SQLite can't drop a constraint, so rebuild."""
    from sqlalchemy import inspect, text
    if not IS_SQLITE:
        return
    insp = inspect(engine)
    has_unique = any(
        "title" in (u.get("column_names") or [])
        for u in insp.get_unique_constraints("projects")
    ) or any(
        i.get("unique") and i.get("column_names") == ["title"]
        for i in insp.get_indexes("projects")
    )
    if not has_unique:
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE projects RENAME TO projects_old"))
        conn.execute(text(
            "CREATE TABLE projects (id INTEGER NOT NULL, title VARCHAR, user_id INTEGER, "
            "PRIMARY KEY (id), FOREIGN KEY(user_id) REFERENCES users (id))"))
        conn.execute(text("INSERT INTO projects (id, title, user_id) SELECT id, title, user_id FROM projects_old"))
        conn.execute(text("DROP TABLE projects_old"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS ix_projects_id ON projects (id)"))


_drop_unique_project_title()

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://ai-project-manager-liart.vercel.app",
        *[o.strip() for o in os.getenv("EXTRA_ORIGINS", "").split(",") if o.strip()],
    ],
    allow_origin_regex=r"https://ai-project-manager-[a-z0-9-]+\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(project_router)
app.include_router(task_router)
app.include_router(ai_router)

@app.get("/")
def home():
    return {"message": "AI Work Organizer Running"}