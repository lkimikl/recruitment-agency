import sys, tempfile, unittest, sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from recruitment import initialize, connect, match_score, create_application, change_stage, add_vacancy, add_candidate, rank_candidates
class RecruitmentTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.db=Path(self.tmp.name)/"test.db"; initialize(self.db)
  with connect(self.db) as c:
   c.execute("INSERT INTO vacancies(title,client,required_skills,min_experience) VALUES('Dev','Client','[\"Python\",\"SQL\"]',2)")
   c.execute("INSERT INTO candidates(full_name,email,skills,experience_years,consent) VALUES('Test','t@x','[\"Python\",\"SQL\"]',2,1)")
 def tearDown(self): self.tmp.cleanup()
 def test_perfect_match(self): self.assertEqual(match_score(['Python','SQL'],['python','SQL'],2,2),100)
 def test_no_requirements(self): self.assertEqual(match_score([],[],0,0),100)
 def test_application_and_transition(self):
  with connect(self.db) as c:
   app=create_application(c,1,1); change_stage(c,app,'SCREENING'); self.assertEqual(c.execute('SELECT stage FROM applications').fetchone()[0],'SCREENING')
 def test_invalid_transition(self):
  with connect(self.db) as c:
   app=create_application(c,1,1)
   with self.assertRaises(ValueError): change_stage(c,app,'HIRED')
 def test_candidate_without_consent_is_rejected(self):
  with connect(self.db) as c:
   c.execute("INSERT INTO candidates(full_name,email,skills,experience_years,consent) VALUES('No consent','n@x','[]',0,0)")
   with self.assertRaises(ValueError): create_application(c,1,2)
 def test_duplicate_application_is_rejected(self):
  with connect(self.db) as c:
   create_application(c,1,1)
   with self.assertRaises(sqlite3.IntegrityError): create_application(c,1,1)
 def test_closed_vacancy_is_rejected(self):
  with connect(self.db) as c:
   c.execute("UPDATE vacancies SET status='CLOSED' WHERE id=1")
   with self.assertRaises(ValueError): create_application(c,1,1)
 def test_add_vacancy_and_candidate(self):
  with connect(self.db) as c:
   vacancy=add_vacancy(c,'Analyst','Client',['SQL','Python'],1)
   candidate=add_candidate(c,'New Candidate','new@example.test',['Python','SQL'],2,True)
   ranked=rank_candidates(c,vacancy)
   self.assertEqual(ranked[0][1]['id'],candidate)
   self.assertEqual(ranked[0][0],100)
 def test_add_candidate_requires_consent(self):
  with connect(self.db) as c:
   with self.assertRaises(ValueError): add_candidate(c,'No Consent','no@example.test',['Python'],1,False)
 def test_add_candidate_rejects_duplicate_email(self):
  with connect(self.db) as c:
   add_candidate(c,'New Candidate','new@example.test',['Python'],1,True)
   with self.assertRaises(sqlite3.IntegrityError): add_candidate(c,'Another','NEW@example.test',['SQL'],1,True)
 def test_schema_rejects_negative_vacancy_experience(self):
  with connect(self.db) as c:
   with self.assertRaises(sqlite3.IntegrityError):
    c.execute("INSERT INTO vacancies(title,client,required_skills,min_experience) VALUES('Bad','Client','[]',-1)")
 def test_schema_rejects_score_above_100(self):
  with connect(self.db) as c:
   with self.assertRaises(sqlite3.IntegrityError):
    c.execute("INSERT INTO applications(vacancy_id,candidate_id,score) VALUES(1,1,101)")
 def test_initialize_adds_guards_to_existing_database(self):
  legacy=Path(self.tmp.name)/"legacy.db"
  c=sqlite3.connect(legacy)
  try:
   c.executescript("""
    CREATE TABLE vacancies (id INTEGER PRIMARY KEY, title TEXT NOT NULL, client TEXT NOT NULL, required_skills TEXT NOT NULL, min_experience INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'OPEN', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE candidates (id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, skills TEXT NOT NULL, experience_years INTEGER NOT NULL, consent INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE applications (id INTEGER PRIMARY KEY, vacancy_id INTEGER NOT NULL REFERENCES vacancies(id), candidate_id INTEGER NOT NULL REFERENCES candidates(id), stage TEXT NOT NULL DEFAULT 'NEW', score REAL NOT NULL DEFAULT 0, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(vacancy_id,candidate_id));
    INSERT INTO vacancies(title,client,required_skills) VALUES('Dev','Client','[]');
    INSERT INTO candidates(full_name,email,skills,experience_years,consent) VALUES('Test','t@x','[]',0,1);
   """)
  finally: c.close()
  initialize(legacy)
  with connect(legacy) as c:
   with self.assertRaises(sqlite3.IntegrityError): c.execute("UPDATE vacancies SET min_experience=-1 WHERE id=1")
   with self.assertRaises(sqlite3.IntegrityError): c.execute("INSERT INTO applications(vacancy_id,candidate_id,score) VALUES(1,1,101)")
if __name__=='__main__': unittest.main()
