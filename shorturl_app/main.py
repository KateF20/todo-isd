import string
import secrets
import sqlite3
from contextlib import asynccontextmanager

from fastapi.responses import RedirectResponse
from fastapi import Depends, FastAPI, HTTPException, Request

from database import get_db, init_db
from schemas import ShortenRequest, ShortenResponse, URLStats

ALPHABET = string.ascii_letters + string.digits
SHORTID_LEN = 6


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Short URL Service", lifespan=lifespan)


def generate_short_id() -> str:
    return ''.join(secrets.choice(ALPHABET) for _ in range(SHORTID_LEN))


def get_row_or_404(db: sqlite3.Connection, short_id: str) -> sqlite3.Row:
    row = db.execute("SELECT * FROM urls WHERE short_id = ?", (short_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail='Short URL not found')
    return row


@app.post('/shorten', response_model=ShortenResponse, status_code=201)
def shorten_url(payload: ShortenRequest, request: Request, db: sqlite3.Connection = Depends(get_db)):
    full_url = str(payload.url)
    while True:
        short_id = generate_short_id()
        try:
            db.execute(
                "INSERT INTO urls (short_id, full_url) VALUES (?, ?)",
                (short_id, full_url),
            )
            break
        except sqlite3.IntegrityError:
            continue  # this short_id is taken, try another one
    return ShortenResponse(
        short_id=short_id,
        short_url=f'{request.base_url}{short_id}',
        full_url=full_url,
    )


@app.get('/stats/{short_id}', response_model=URLStats)
def get_stats(short_id: str, db: sqlite3.Connection = Depends(get_db)):
    row = get_row_or_404(db, short_id)
    return URLStats(
        short_id=row['short_id'],
        full_url=row['full_url'],
        created_at=row['created_at'],
        clicks=row['clicks'],
    )


@app.get('/{short_id}')
def redirect_to_full_url(short_id: str, db: sqlite3.Connection = Depends(get_db)):
    row = get_row_or_404(db, short_id)
    db.execute("UPDATE urls SET clicks = clicks + 1 WHERE short_id = ?", (short_id,))
    return RedirectResponse(url=row['full_url'])
