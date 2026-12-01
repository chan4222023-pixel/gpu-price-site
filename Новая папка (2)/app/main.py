import os, time
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from .db import conn

app = FastAPI(title="Цены на видеокарты")
DAY = 86400

def daily(c, gpu_id, days):
    """Цена по магазинам на каждый день (последняя известная), None если данных ещё нет."""
    end = int(time.time()) // DAY * DAY
    dates = [end - (days - 1 - i) * DAY for i in range(days)]
    out = {}
    for l in c.execute("select l.id, s.name from listings l join shops s on s.id=l.shop_id where l.gpu_id=?", (gpu_id,)).fetchall():
        rows = c.execute("select ts, price from prices where listing_id=? and ts<? order by ts", (l["id"], end + DAY)).fetchall()
        i, last, arr = 0, None, []
        for d in dates:
            while i < len(rows) and rows[i]["ts"] < d + DAY:
                last = rows[i]["price"]; i += 1
            arr.append(last)
        out[l["name"]] = arr
    return dates, out

def best_at(series, idx):
    v = [a[idx] for a in series.values() if a[idx] is not None]
    return min(v) if v else None

def change(series, idx):
    a, b = best_at(series, -1), best_at(series, idx)
    return round((a - b) / b * 100, 1) if a and b else None

@app.get("/api/meta")
def meta():
    c = conn()
    return {"demo": bool(c.execute("select count(*) from listings where demo=1").fetchone()[0]),
            "updated": c.execute("select max(ts) from prices").fetchone()[0]}

@app.get("/api/gpus")
def gpus():
    c, res = conn(), []
    for g in c.execute("select * from gpus order by brand, name").fetchall():
        _, s = daily(c, g["id"], 91)
        res.append({**dict(g), "price": best_at(s, -1), "ch30": change(s, -31), "ch90": change(s, 0)})
    return res

@app.get("/api/gpus/{gid}")
def gpu(gid: int):
    c = conn()
    g = c.execute("select * from gpus where id=?", (gid,)).fetchone()
    if not g: raise HTTPException(404)
    offers = []
    for r in c.execute("""select s.name shop, s.search_url, l.url, l.demo, p.price, p.in_stock, p.ts from listings l
        join shops s on s.id=l.shop_id join prices p on p.listing_id=l.id
        and p.ts=(select max(ts) from prices where listing_id=l.id) where l.gpu_id=?""", (gid,)).fetchall():
        offers.append({"shop": r["shop"], "price": r["price"], "in_stock": bool(r["in_stock"]), "ts": r["ts"],
                       "url": r["url"] or (r["search_url"] + g["name"]) })
    offers.sort(key=lambda o: o["price"])
    return {**dict(g), "offers": offers}

@app.get("/api/gpus/{gid}/history")
def history(gid: int, days: int = 365):
    days = max(7, min(days, 730))
    dates, series = daily(conn(), gid, days)
    return {"dates": [datetime.fromtimestamp(d, timezone.utc).strftime("%Y-%m-%d") for d in dates], "series": series}

app.mount("/", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "..", "static"), html=True), name="static")
