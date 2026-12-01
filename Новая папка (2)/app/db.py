import os, sqlite3
DB = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "prices.db"))
SCHEMA = """
create table if not exists gpus(id integer primary key, name text unique, brand text, mem text);
create table if not exists shops(id integer primary key, name text unique, search_url text);
create table if not exists listings(id integer primary key, gpu_id int, shop_id int, url text, demo int default 0, unique(gpu_id, shop_id));
create table if not exists prices(listing_id int, ts integer, price integer, in_stock int);
create index if not exists ix_prices on prices(listing_id, ts);
"""
def conn():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c
