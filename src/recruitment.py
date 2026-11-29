"""Учебный прототип рекрутингового агентства (Python, процедурный стиль)."""
from __future__ import annotations
import argparse, json, sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable

DB = Path(__file__).resolve().parents[1] / "data" / "recruitment.db"
SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS vacancies (
 id INTEGER PRIMARY KEY, title TEXT NOT NULL, client TEXT NOT NULL,
 required_skills TEXT NOT NULL, min_experience INTEGER NOT NULL DEFAULT 0 CHECK(min_experience >= 0),
 status TEXT NOT NULL CHECK(status IN ('OPEN','CLOSED')) DEFAULT 'OPEN',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS candidates (
 id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
 skills TEXT NOT NULL, experience_years INTEGER NOT NULL CHECK(experience_years >= 0),
 consent INTEGER NOT NULL CHECK(consent IN (0,1)), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS applications (
 id INTEGER PRIMARY KEY, vacancy_id INTEGER NOT NULL REFERENCES vacancies(id),
 candidate_id INTEGER NOT NULL REFERENCES candidates(id),
 stage TEXT NOT NULL CHECK(stage IN ('NEW','SCREENING','INTERVIEW','OFFER','HIRED','REJECTED')) DEFAULT 'NEW',
 score REAL NOT NULL DEFAULT 0 CHECK(score BETWEEN 0 AND 100), updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(vacancy_id,candidate_id));
-- CHECK constraints protect newly created databases; these triggers also
-- enforce the same rules in databases created before the constraints existed.
CREATE TRIGGER IF NOT EXISTS vacancies_min_experience_insert
BEFORE INSERT ON vacancies WHEN NEW.min_experience < 0
BEGIN SELECT RAISE(ABORT, 'min_experience must be non-negative'); END;
CREATE TRIGGER IF NOT EXISTS vacancies_min_experience_update
BEFORE UPDATE OF min_experience ON vacancies WHEN NEW.min_experience < 0
BEGIN SELECT RAISE(ABORT, 'min_experience must be non-negative'); END;
CREATE TRIGGER IF NOT EXISTS applications_score_insert
BEFORE INSERT ON applications WHEN NEW.score < 0 OR NEW.score > 100
BEGIN SELECT RAISE(ABORT, 'score must be between 0 and 100'); END;
CREATE TRIGGER IF NOT EXISTS applications_score_update
BEFORE UPDATE OF score ON applications WHEN NEW.score < 0 OR NEW.score > 100
BEGIN SELECT RAISE(ABORT, 'score must be between 0 and 100'); END;
"""
ALLOWED = {"NEW":"SCREENING,REJECTED", "SCREENING":"INTERVIEW,REJECTED", "INTERVIEW":"OFFER,REJECTED", "OFFER":"HIRED,REJECTED", "HIRED":"", "REJECTED":""}
@contextmanager
def connect(path: Path = DB):
    path.parent.mkdir(parents=True, exist_ok=True)
    con=sqlite3.connect(path); con.row_factory=sqlite3.Row; con.execute("PRAGMA foreign_keys=ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback(); raise
    finally:
        con.close()
def initialize(path: Path = DB):
    with connect(path) as con: con.executescript(SCHEMA)
def add_vacancy(con, title: str, client: str, skills: Iterable[str], min_experience: int):
    title=title.strip(); client=client.strip()
    normalized=sorted({str(x).strip() for x in skills if str(x).strip()},key=str.casefold)
    if not title or not client: raise ValueError("Название вакансии и заказчик обязательны")
    if not isinstance(min_experience,int) or min_experience < 0: raise ValueError("Требуемый опыт должен быть целым числом не меньше нуля")
    if not normalized: raise ValueError("Укажите хотя бы один обязательный навык")
    cur=con.execute("INSERT INTO vacancies(title,client,required_skills,min_experience) VALUES(?,?,?,?)",
                    (title,client,json.dumps(normalized,ensure_ascii=False),min_experience))
    return cur.lastrowid
def add_candidate(con, full_name: str, email: str, skills: Iterable[str], experience_years: int, consent: bool):
    full_name=full_name.strip(); email=email.strip().casefold()
    normalized=sorted({str(x).strip() for x in skills if str(x).strip()},key=str.casefold)
    if not full_name: raise ValueError("Укажите имя кандидата")
    if "@" not in email or email.startswith("@") or email.endswith("@"): raise ValueError("Укажите корректный email")
    if not isinstance(experience_years,int) or experience_years < 0: raise ValueError("Стаж должен быть целым числом не меньше нуля")
    if not normalized: raise ValueError("Укажите хотя бы один навык")
    if consent is not True: raise ValueError("Для регистрации требуется согласие на обработку данных")
    cur=con.execute("INSERT INTO candidates(full_name,email,skills,experience_years,consent) VALUES(?,?,?,?,1)",
                    (full_name,email,json.dumps(normalized,ensure_ascii=False),experience_years))
    return cur.lastrowid
def match_score(required: Iterable[str], skills: Iterable[str], min_experience: int, experience: int) -> float:
    """Доля совпавших обязательных навыков (70%) + соответствие опыта (30%). O(R)."""
    req={str(x).strip().casefold() for x in required if str(x).strip()}
    have={str(x).strip().casefold() for x in skills if str(x).strip()}
    skill_part=(len(req & have)/len(req)) if req else 1.0
    exp_part=min(1.0, experience/min_experience) if min_experience > 0 else 1.0
    return round(100*(0.7*skill_part+0.3*exp_part),2)
def rank_candidates(con, vacancy_id: int):
    vacancy=con.execute("SELECT * FROM vacancies WHERE id=? AND status='OPEN'",(vacancy_id,)).fetchone()
    if not vacancy: raise ValueError("Открытая вакансия не найдена")
    required=json.loads(vacancy['required_skills'])
    rows=con.execute("""SELECT c.*, a.id application_id, a.stage FROM candidates c
       LEFT JOIN applications a ON a.candidate_id=c.id AND a.vacancy_id=?
       WHERE c.consent=1""",(vacancy_id,)).fetchall()
    result=[]
    for c in rows:
        score=match_score(required,json.loads(c['skills']),vacancy['min_experience'],c['experience_years'])
        result.append((score,c))
    return sorted(result,key=lambda item:(-item[0],item[1]['full_name'].casefold()))
def create_application(con, vacancy_id: int, candidate_id: int):
    if not con.execute("SELECT 1 FROM vacancies WHERE id=? AND status='OPEN'",(vacancy_id,)).fetchone(): raise ValueError("Вакансия закрыта или не найдена")
    candidate=con.execute("SELECT * FROM candidates WHERE id=? AND consent=1",(candidate_id,)).fetchone()
    if not candidate: raise ValueError("Кандидат не найден либо отсутствует согласие на обработку данных")
    v=con.execute("SELECT * FROM vacancies WHERE id=?",(vacancy_id,)).fetchone()
    score=match_score(json.loads(v['required_skills']),json.loads(candidate['skills']),v['min_experience'],candidate['experience_years'])
    cur=con.execute("INSERT INTO applications(vacancy_id,candidate_id,score) VALUES(?,?,?)",(vacancy_id,candidate_id,score))
    return cur.lastrowid

def change_stage(con, application_id: int, target: str):
    row=con.execute("SELECT stage FROM applications WHERE id=?",(application_id,)).fetchone()
    if not row: raise ValueError("Отклик не найден")
    if target not in ALLOWED.get(row['stage'],"").split(','): raise ValueError(f"Недопустимый переход {row['stage']} -> {target}")
    con.execute("UPDATE applications SET stage=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",(target,application_id))

def seed(path: Path = DB):
    initialize(path)
    with connect(path) as con:
        if con.execute("SELECT count(*) FROM vacancies").fetchone()[0]: return
        con.execute("INSERT INTO vacancies(title,client,required_skills,min_experience) VALUES(?,?,?,?)",("Python-разработчик","ООО Пример","[\"Python\",\"SQL\",\"Git\"]",2))
        con.execute("INSERT INTO candidates(full_name,email,skills,experience_years,consent) VALUES(?,?,?,?,1)",("Иван Петров","ivan@example.test","[\"Python\",\"SQL\",\"Git\"]",3))
        con.execute("INSERT INTO candidates(full_name,email,skills,experience_years,consent) VALUES(?,?,?,?,1)",("Анна Смирнова","anna@example.test","[\"Python\",\"Git\"]",1))
        app_id=create_application(con,1,1)
        app2=create_application(con,1,2)
        change_stage(con,app2,"SCREENING")

def main():
    parser=argparse.ArgumentParser(description="Учебная система подбора персонала")
    sub=parser.add_subparsers(dest="cmd",required=True); sub.add_parser("init"); sub.add_parser("seed"); sub.add_parser("vacancies")
    p=sub.add_parser("candidates"); p.add_argument("vacancy_id",type=int)
    args=parser.parse_args()
    if args.cmd=="init": initialize(); print(f"БД создана: {DB}")
    elif args.cmd=="seed": seed(); print("Демонстрационные данные добавлены")
    elif args.cmd=="vacancies":
        initialize()
        with connect() as con:
            for v in con.execute("SELECT id,title,client,min_experience FROM vacancies WHERE status='OPEN'"): print(f"{v['id']}: {v['title']} | заказчик: {v['client']} | опыт от {v['min_experience']} лет")
    elif args.cmd=="candidates":
        initialize()
        with connect() as con:
            for score,c in rank_candidates(con,args.vacancy_id): print(f"{score:5.1f}% | {c['full_name']} | опыт {c['experience_years']} лет | навыки {', '.join(json.loads(c['skills']))}")
if __name__=="__main__": main()

