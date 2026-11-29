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
if __name__=='__main__': unittest.main()
