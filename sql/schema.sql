PRAGMA foreign_keys = ON;
CREATE TABLE vacancies (id INTEGER PRIMARY KEY, title TEXT NOT NULL, client TEXT NOT NULL, required_skills TEXT NOT NULL, min_experience INTEGER NOT NULL DEFAULT 0 CHECK(min_experience>=0), status TEXT NOT NULL DEFAULT 'OPEN' CHECK(status IN ('OPEN','CLOSED')), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE candidates (id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, skills TEXT NOT NULL, experience_years INTEGER NOT NULL CHECK(experience_years>=0), consent INTEGER NOT NULL CHECK(consent IN (0,1)), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE applications (id INTEGER PRIMARY KEY, vacancy_id INTEGER NOT NULL REFERENCES vacancies(id), candidate_id INTEGER NOT NULL REFERENCES candidates(id), stage TEXT NOT NULL DEFAULT 'NEW' CHECK(stage IN ('NEW','SCREENING','INTERVIEW','OFFER','HIRED','REJECTED')), score REAL NOT NULL DEFAULT 0 CHECK(score BETWEEN 0 AND 100), updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(vacancy_id,candidate_id));
-- CHECK constraints protect new databases. Triggers also protect existing databases
-- when the application initializes a database created with an older schema.
CREATE TRIGGER vacancies_min_experience_insert BEFORE INSERT ON vacancies WHEN NEW.min_experience < 0 BEGIN SELECT RAISE(ABORT, 'min_experience must be non-negative'); END;
CREATE TRIGGER vacancies_min_experience_update BEFORE UPDATE OF min_experience ON vacancies WHEN NEW.min_experience < 0 BEGIN SELECT RAISE(ABORT, 'min_experience must be non-negative'); END;
CREATE TRIGGER applications_score_insert BEFORE INSERT ON applications WHEN NEW.score < 0 OR NEW.score > 100 BEGIN SELECT RAISE(ABORT, 'score must be between 0 and 100'); END;
CREATE TRIGGER applications_score_update BEFORE UPDATE OF score ON applications WHEN NEW.score < 0 OR NEW.score > 100 BEGIN SELECT RAISE(ABORT, 'score must be between 0 and 100'); END;
