<<<<<<< HEAD
# Подбор персонала в кадровом агентстве

Учебный прототип для регистрации вакансий и кандидатов, ведения откликов по этапам и ранжирования кандидатов по совпадению навыков и опыту. Персональные данные в примерах синтетические.

## Требования
- Python 3.10+ (только стандартная библиотека)
- Java 17+ для демонстрационной ООП-реализации алгоритма

## Python
Из каталога проекта:

```powershell
python src/recruitment.py init
python src/recruitment.py seed
python src/recruitment.py vacancies
python src/recruitment.py candidates 1
python src/webapp.py --seed-demo
python -m unittest discover -s tests -v
```

БД SQLite `data/recruitment.db` создаётся командой `init`. Команда `seed` загружает демонстрационные данные. `candidates <vacancy_id>` выводит рейтинг. Команда `python src/webapp.py --seed-demo` запускает веб-панель на `http://127.0.0.1:8000`; остановка — `Ctrl+C`.

## Java
```powershell
javac -encoding UTF-8 -d build src/main/java/ru/mirea/recruitment/*.java
java -cp build ru.mirea.recruitment.Demo
```
Java-код реализует тот же алгоритм подбора на типизированных объектах; SQLite используется Python-подсистемой.

## Структура
- `src/recruitment.py` — Python CLI, схема SQLite и процедурный алгоритм.
- `src/webapp.py` и `ui/index.html` — локальный HTTP-сервер и адаптивный веб-интерфейс.
- `src/main/java/...` — объектно-ориентированная Java-реализация ранжирования.
- `sql/schema.sql` — физическая схема БД.
- `docs/process.bpmn` — BPMN 2.0 процесс обработки заявки.
- `tests/` — модульные проверки алгоритма и переходов статусов.
=======
# recruitment-agency
>>>>>>> c04d78fb92abe574b3640a855cfa0853e1271767
