import csv, random, sys, time
from .db import conn

SHOPS = {"DNS": "https://www.dns-shop.ru/search/?q=", "Ситилинк": "https://www.citilink.ru/search/?text=",
         "М.Видео": "https://www.mvideo.ru/product-list-page?q=", "Ozon": "https://www.ozon.ru/search/?text=",
         "Регард": "https://www.regard.ru/catalog?search="}
MULT = {"DNS": 1.0, "Ситилинк": 1.03, "М.Видео": 1.08, "Ozon": 0.97, "Регард": 1.01}
GPUS = """GTX 1650|NVIDIA|4 ГБ|14000
GTX 1660 Super|NVIDIA|6 ГБ|18000
RTX 2060|NVIDIA|6 ГБ|21000
RTX 3050|NVIDIA|8 ГБ|21000
RTX 3060 12GB|NVIDIA|12 ГБ|28000
RTX 3060 Ti|NVIDIA|8 ГБ|38000
RTX 3070|NVIDIA|8 ГБ|45000
RTX 3070 Ti|NVIDIA|8 ГБ|50000
RTX 3080|NVIDIA|10 ГБ|60000
RTX 3090|NVIDIA|24 ГБ|95000
RTX 4060|NVIDIA|8 ГБ|33000
RTX 4060 Ti|NVIDIA|8 ГБ|42000
RTX 4060 Ti 16GB|NVIDIA|16 ГБ|50000
RTX 4070|NVIDIA|12 ГБ|58000
RTX 4070 Super|NVIDIA|12 ГБ|65000
RTX 4070 Ti|NVIDIA|12 ГБ|78000
RTX 4070 Ti Super|NVIDIA|16 ГБ|92000
RTX 4080|NVIDIA|16 ГБ|110000
RTX 4080 Super|NVIDIA|16 ГБ|120000
RTX 4090|NVIDIA|24 ГБ|220000
RTX 5050|NVIDIA|8 ГБ|30000
RTX 5060|NVIDIA|8 ГБ|40000
RTX 5060 Ti|NVIDIA|16 ГБ|58000
RTX 5070|NVIDIA|12 ГБ|62000
RTX 5070 Ti|NVIDIA|16 ГБ|95000
RTX 5080|NVIDIA|16 ГБ|135000
RTX 5090|NVIDIA|32 ГБ|300000
RX 580|AMD|8 ГБ|9000
RX 6500 XT|AMD|4 ГБ|12000
RX 6600|AMD|8 ГБ|20000
RX 6650 XT|AMD|8 ГБ|22000
RX 6700 XT|AMD|12 ГБ|33000
RX 6750 XT|AMD|12 ГБ|36000
RX 6800|AMD|16 ГБ|40000
RX 6800 XT|AMD|16 ГБ|48000
RX 7600|AMD|8 ГБ|27000
RX 7700 XT|AMD|12 ГБ|45000
RX 7800 XT|AMD|16 ГБ|52000
RX 7900 GRE|AMD|16 ГБ|62000
RX 7900 XT|AMD|20 ГБ|85000
RX 7900 XTX|AMD|24 ГБ|105000
RX 9060 XT|AMD|16 ГБ|48000
RX 9070|AMD|16 ГБ|62000
RX 9070 XT|AMD|16 ГБ|70000
Arc A580|Intel|8 ГБ|15000
Arc A750|Intel|8 ГБ|19000
Arc A770|Intel|16 ГБ|26000
Arc B570|Intel|10 ГБ|22000
Arc B580|Intel|12 ГБ|28000"""

def shop_id(c, n):
    c.execute("insert or ignore into shops(name,search_url) values(?,?)", (n, SHOPS.get(n, "")))
    return c.execute("select id from shops where name=?", (n,)).fetchone()[0]

def gpu_id(c, n, b="", m=""):
    c.execute("insert or ignore into gpus(name,brand,mem) values(?,?,?)", (n, b, m))
    return c.execute("select id from gpus where name=?", (n,)).fetchone()[0]

def seed_demo():
    c = conn()
    if c.execute("select count(*) from prices").fetchone()[0]:
        return print("в базе уже есть данные")
    rnd, day = random.Random(1), 86400
    now = int(time.time()) // day * day
    sids = [(shop_id(c, n), k) for n, k in MULT.items()]
    for line in GPUS.splitlines():
        n, b, m, p = line.split("|")
        g = gpu_id(c, n, b, m)
        for sid, k in sids:
            c.execute("insert or ignore into listings(gpu_id,shop_id,url,demo) values(?,?,'',1)", (g, sid))
            lid = c.execute("select id from listings where gpu_id=? and shop_id=?", (g, sid)).fetchone()[0]
            v, rows = int(p) * k * rnd.uniform(.9, 1.15), []
            for d in range(365, -1, -1):
                v *= 1 + rnd.uniform(-.012, .012)
                rows.append((lid, now - d * day + 43200, round(v / 100) * 100, int(rnd.random() > .12)))
            c.executemany("insert into prices values(?,?,?,?)", rows)
    c.commit()
    print("демо-данные созданы")

def clear_demo():
    c = conn()
    c.execute("delete from prices where listing_id in (select id from listings where demo=1)")
    c.execute("delete from listings where demo=1")
    c.commit()
    print("демо-данные удалены")

def import_csv(path):
    """CSV: gpu,brand,mem,shop,url — по строке на товар в магазине."""
    c = conn()
    for r in csv.DictReader(open(path, encoding="utf-8")):
        g, s = gpu_id(c, r["gpu"], r.get("brand", ""), r.get("mem", "")), shop_id(c, r["shop"])
        c.execute("insert or ignore into listings(gpu_id,shop_id,url) values(?,?,?)", (g, s, r["url"]))
        c.execute("update listings set url=?, demo=0 where gpu_id=? and shop_id=?", (r["url"], g, s))
    c.commit()
    print("импортировано")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "seed-demo": seed_demo()
    elif cmd == "clear-demo": clear_demo()
    elif cmd == "import" and len(sys.argv) > 2: import_csv(sys.argv[2])
    elif cmd == "collect":
        from .collect import run; run()
    else: print("команды: seed-demo | clear-demo | import file.csv | collect")
