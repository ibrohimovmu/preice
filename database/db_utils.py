import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/smm_bot.db")

def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def q(sql, params=(), fetch="all"):
    c = conn()
    try:
        cur = c.execute(sql, params)
        if fetch == "all":
            result = [dict(r) for r in cur.fetchall()]
        elif fetch == "one":
            r = cur.fetchone()
            result = dict(r) if r else None
        else:
            result = None
        return result
    finally:
        c.close()

def execute(sql, params=()):
    c = conn()
    try:
        c.execute(sql, params)
        c.commit()
    finally:
        c.close()
