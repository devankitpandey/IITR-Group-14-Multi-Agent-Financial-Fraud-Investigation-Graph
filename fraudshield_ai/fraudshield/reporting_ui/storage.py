"""Owner: Aaryan — SQLite case persistence."""
import sqlite3
from pathlib import Path
DB=Path('data/cases.sqlite')
def save(case,path=DB):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(path) as c:
        c.execute('CREATE TABLE IF NOT EXISTS cases(case_id TEXT PRIMARY KEY, json TEXT NOT NULL)')
        c.execute('INSERT OR REPLACE INTO cases VALUES(?,?)',(case.case_id,case.model_dump_json()))
def load(case_id,path=DB):
    from fraudshield.schemas import Case
    with sqlite3.connect(path) as c:
        row=c.execute('SELECT json FROM cases WHERE case_id=?',(case_id,)).fetchone()
    return Case.model_validate_json(row[0]) if row else None
