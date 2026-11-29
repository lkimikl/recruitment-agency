"""Локальный веб-интерфейс для учебной системы подбора персонала."""
from __future__ import annotations
import argparse, json, sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import recruitment as core

UI = Path(__file__).resolve().parents[1] / "ui" / "index.html"

class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, value):
        body=json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status); self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/":
            body=UI.read_bytes(); self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return
        if path=="/api/vacancies":
            with core.connect() as con:
                rows=con.execute("SELECT id,title,client,required_skills,min_experience,status FROM vacancies WHERE status='OPEN' ORDER BY id").fetchall()
            return self.send_json(200,[{"id":r["id"],"title":r["title"],"client":r["client"],"skills":json.loads(r["required_skills"]),"minExperience":r["min_experience"],"status":r["status"]} for r in rows])
        if path.startswith("/api/vacancies/") and path.endswith("/candidates"):
            try: vacancy_id=int(path.split("/")[3])
            except (ValueError,IndexError): return self.send_json(400,{"error":"Некорректный номер вакансии"})
            try:
                with core.connect() as con:
                    ranked=core.rank_candidates(con,vacancy_id)
                    data=[]
                    for score,c in ranked:
                        data.append({"id":c["id"],"name":c["full_name"],"email":c["email"],"skills":json.loads(c["skills"]),"experience":c["experience_years"],"score":score,"applicationId":c["application_id"],"stage":c["stage"]})
                return self.send_json(200,data)
            except ValueError as exc: return self.send_json(404,{"error":str(exc)})
        if path=="/api/applications":
            with core.connect() as con:
                rows=con.execute("""SELECT a.id,a.stage,a.score,v.title,c.full_name FROM applications a
                 JOIN vacancies v ON v.id=a.vacancy_id JOIN candidates c ON c.id=a.candidate_id ORDER BY a.id DESC""").fetchall()
            return self.send_json(200,[dict(r) for r in rows])
        return self.send_json(404,{"error":"Маршрут не найден"})
    def do_POST(self):
        path=urlparse(self.path).path
        try: data=json.loads(self.rfile.read(int(self.headers.get("Content-Length","0"))))
        except (ValueError,UnicodeDecodeError): return self.send_json(400,{"error":"Некорректный JSON"})
        if path=="/api/vacancies":
            try:
                with core.connect() as con:
                    vacancy_id=core.add_vacancy(con,str(data["title"]),str(data["client"]),data["skills"],int(data["minExperience"]))
                return self.send_json(201,{"id":vacancy_id})
            except (ValueError,KeyError,TypeError) as exc: return self.send_json(400,{"error":str(exc)})
        if path=="/api/candidates":
            try:
                with core.connect() as con:
                    candidate_id=core.add_candidate(con,str(data["fullName"]),str(data["email"]),data["skills"],int(data["experience"]),data.get("consent") is True)
                return self.send_json(201,{"id":candidate_id})
            except (ValueError,KeyError,TypeError) as exc: return self.send_json(400,{"error":str(exc)})
            except sqlite3.IntegrityError: return self.send_json(409,{"error":"Кандидат с таким email уже зарегистрирован"})
        if path!="/api/applications": return self.send_json(404,{"error":"Маршрут не найден"})
        try:
            with core.connect() as con: app_id=core.create_application(con,int(data["vacancyId"]),int(data["candidateId"]))
            return self.send_json(201,{"id":app_id,"stage":"NEW"})
        except (ValueError,KeyError,TypeError) as exc: return self.send_json(400,{"error":str(exc)})
        except Exception as exc: return self.send_json(409,{"error":"Отклик уже существует либо нарушено ограничение данных"})
    def do_PATCH(self):
        parts=urlparse(self.path).path.strip("/").split("/")
        if len(parts)!=3 or parts[:2]!=["api","applications"]: return self.send_json(404,{"error":"Маршрут не найден"})
        try: app_id=int(parts[2]); data=json.loads(self.rfile.read(int(self.headers.get("Content-Length","0"))))
        except (ValueError,UnicodeDecodeError): return self.send_json(400,{"error":"Некорректный запрос"})
        try:
            with core.connect() as con: core.change_stage(con,app_id,str(data["stage"]))
            return self.send_json(200,{"id":app_id,"stage":data["stage"]})
        except (ValueError,KeyError) as exc: return self.send_json(400,{"error":str(exc)})
    def log_message(self, fmt, *args): print("%s - %s"%(self.address_string(),fmt%args))

def main():
    parser=argparse.ArgumentParser(description="Веб-интерфейс учебного прототипа")
    parser.add_argument("--host",default="127.0.0.1"); parser.add_argument("--port",type=int,default=8000); parser.add_argument("--seed-demo",action="store_true")
    args=parser.parse_args(); core.initialize()
    if args.seed_demo: core.seed()
    server=ThreadingHTTPServer((args.host,args.port),Handler)
    print(f"Откройте http://{args.host}:{args.port}")
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nСервер остановлен")
    finally: server.server_close()
if __name__=="__main__": main()

