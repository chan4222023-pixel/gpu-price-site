# Цены на видеокарты

Сайт сравнения цен: каталог, цены по магазинам (DNS, Ситилинк и др.), график истории цен.

## Запуск (демо-данные)
    pip install -r requirements.txt
    python -m app.cli seed-demo
    uvicorn app.main:app --port 8000     # http://localhost:8000

## Реальные цены
1. Скопируй `listings.example.csv` в `listings.csv` и впиши ссылки на страницы товаров (по строке на пару «видеокарта + магазин»).
2. `python -m app.cli clear-demo` (убрать демо) → `python -m app.cli import listings.csv`
3. `python -m app.cli collect` — один сбор цен. Для постоянной работы: `docker compose up -d` (сбор каждые 6 часов) или cron.
4. Если магазин отдаёт пустую страницу/капчу (у DNS так бывает): `pip install playwright && playwright install chromium`, запуск с `USE_PLAYWRIGHT=1`.

Цена берётся из разметки schema.org (JSON-LD) на странице товара; если у магазина другая вёрстка, правь `app/scrapers.py`.
История копится с первого сбора. Проверь правила (robots.txt, условия) каждого магазина или ищи у них официальные API/прайс-листы.

## Выкладка
VPS + `docker compose up -d` + домен и HTTPS (Caddy/nginx).
