"""Run a .sql file against a SQLite database READ-ONLY, printing rows as text.

For a server that has python3 but not the sqlite3 command line tool - which is most servers running
a python application. Reads the SQL on stdin so nothing is written anywhere:

    python3 scripts/sql/run_sql_readonly.py /srv/astrology/var/app.db < scripts/sql/growth_numbers.sql

Dot-commands (.mode, .headers) and -- comments are skipped, since those belong to the sqlite3 shell.
A statement that fails is reported and the rest still run: one unsupported query should not cost the
other fifteen.
"""

import sys, sqlite3
con = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True)
for chunk in sys.stdin.read().split(";"):
    body = "\n".join(l for l in chunk.splitlines() if not l.strip().startswith(("-", ".")))
    if not body.strip():
        continue
    try:
        cur = con.execute(body)
    except Exception as exc:
        print("-- skipped:", exc)
        continue
    cols = [d[0] for d in cur.description] if cur.description else []
    rows = cur.fetchall()
    if cols and rows and len(cols) > 1:
        print(" | ".join(cols))
    for row in rows:
        print(" | ".join("" if v is None else str(v) for v in row))
