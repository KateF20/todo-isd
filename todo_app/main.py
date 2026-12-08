import sqlite3
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException

from database import get_db, init_db
from schemas import Task, TaskCreate, TaskUpdate


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title='Todo App Mini Tasks', lifespan=lifespan)


def row_to_task(row: sqlite3.Row) -> Task:
    return Task(
        id=row['id'],
        title=row['title'],
        description=row['description'],
        completed=bool(row['completed']),
    )


def get_row_or_404(db: sqlite3.Connection, task_id: int) -> sqlite3.Row:
    row = db.execute("SELECT * FROM items WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail='Task not found')
    return row


@app.post('/items', response_model=Task, status_code=201)
def create_task(task: TaskCreate, db: sqlite3.Connection = Depends(get_db)):
    cur = db.execute(
        "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
        (task.title, task.description, int(task.completed)),
    )
    return Task(id=cur.lastrowid, **task.model_dump())


@app.get("/items", response_model=list[Task])
def get_all_tasks(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("SELECT * FROM items ORDER BY id").fetchall()
    return [row_to_task(r) for r in rows]


@app.get("/items/{task_id}", response_model=Task)
def get_task_by_id(task_id: int, db: sqlite3.Connection = Depends(get_db)):
    return row_to_task(get_row_or_404(db, task_id))


@app.put("/items/{task_id}", response_model=Task)
def update_task(task_id: int, update: TaskUpdate, db: sqlite3.Connection = Depends(get_db)):
    current = row_to_task(get_row_or_404(db, task_id))
    data = current.model_dump() | update.model_dump(exclude_unset=True)
    db.execute(
        "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?",
        (data['title'], data['description'], int(data['completed']), task_id),
    )
    return Task(**data)


@app.delete("/items/{task_id}", status_code=204)
def delete_task(task_id: int, db: sqlite3.Connection = Depends(get_db)):
    get_row_or_404(db, task_id)
    db.execute("DELETE FROM items WHERE id = ?", (task_id,))
