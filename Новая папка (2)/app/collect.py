import random, time
from .db import conn
from .scrapers import fetch_price

def run():
    c = conn()
    rows = c.execute("select id, url from listings where demo=0 and url!=''").fetchall()
    ok = 0
    for r in rows:
        try:
            res = fetch_price(r["url"])
        except Exception as e:
            print("ERR", r["url"], e)
            res = None
        if res:
            c.execute("insert into prices values(?,?,?,?)", (r["id"], int(time.time()), res[0], int(res[1])))
            c.commit()
            ok += 1
        else:
            print("нет цены:", r["url"])
        time.sleep(random.uniform(2, 6))  # не долбим магазины
    print(f"готово: {ok}/{len(rows)}")
