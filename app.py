"""Single-site scheduling sandbox. All records and demand samples are fictional."""
import random
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

ROOT = Path(__file__).parent
TEAMS = ["General", "Dental", "Vision"]
HOURS = [f"{h:02d}:{m:02d}" for h in range(9, 17) for m in (0, 30)]
PATIENTS = [f"Demo-{n:02d}" for n in range(1, 31)]


class Booking(BaseModel):
    day: date
    team: str
    patient: str
    slot: str


@lru_cache(maxsize=3)
def model(team):
    idx = TEAMS.index(team)
    rng = random.Random(150 + idx)
    x, y = [], []
    for i in range(52 * 7):
        x.append([i % 7])
        expected = [15, 13, 11, 12, 14, 8, 5][i % 7] - 2 * idx
        y.append(max(0, expected + rng.randint(-3, 3)))
    estimator = RandomForestRegressor(n_estimators=48, random_state=17)
    estimator.fit(x[:-56], y[:-56])
    error = mean_absolute_error(y[-56:], estimator.predict(x[-56:]))
    return estimator.fit(x, y), round(float(error), 2)


def create_app(path=ROOT / "clinic.sqlite"):
    app = FastAPI(title="Dayward scheduling demo")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT, team TEXT, patient TEXT, slot TEXT,
            UNIQUE(day, team, slot), UNIQUE(day, patient, slot))""")

    @app.get("/api/options")
    def options():
        return dict(teams=TEAMS, patients=PATIENTS, slots=HOURS, today=date.today())

    @app.get("/api/schedule")
    def schedule(day: date, team: str):
        if team not in TEAMS:
            raise HTTPException(422, "Unknown department.")
        with closing(sqlite3.connect(path)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("SELECT * FROM visits WHERE day=? AND team=? ORDER BY slot",
                              (day.isoformat(), team)).fetchall()
        estimator, error = model(team)
        days = [day + timedelta(days=i) for i in range(7)]
        estimates = estimator.predict([[d.weekday()] for d in days])
        return dict(visits=[dict(row) for row in rows], mae=error,
                    forecast=[dict(day=d, visits=round(float(n))) for d, n in zip(days, estimates)])

    @app.post("/api/visits", status_code=201)
    def book(item: Booking):
        if item.team not in TEAMS or item.slot not in HOURS or item.patient not in PATIENTS:
            raise HTTPException(422, "Choose a listed team, demo ID and slot.")
        try:
            with closing(sqlite3.connect(path)) as db, db:
                row = db.execute("INSERT INTO visits(day,team,patient,slot) VALUES(?,?,?,?)",
                                 (item.day.isoformat(), item.team, item.patient, item.slot))
                return {"id": row.lastrowid}
        except sqlite3.IntegrityError:
            raise HTTPException(409, "This department or patient is already booked at that time.") from None

    @app.delete("/api/visits/{visit_id}")
    def cancel(visit_id: int):
        with closing(sqlite3.connect(path)) as db, db:
            if not db.execute("DELETE FROM visits WHERE id=?", (visit_id,)).rowcount:
                raise HTTPException(404, "Booking no longer exists.")
        return {"cancelled": visit_id}

    app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
    return app


app = create_app()
