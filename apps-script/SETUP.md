# Бот у Google Apps Script: налаштування (≈15 хвилин, один раз)

Безкоштовно, у твоєму Google-акаунті, без нових сервісів. Google щохвилини
перевіряє повідомлення боту, тож `/deep` і `/news` спрацьовують приблизно за
хвилину, а бриф чи денний випуск приходить за ~20–30 хв.

## 1. Токени API-запуску двох завдань Claude

1. Відкрий https://claude.ai/code/routines
2. **Horizon deep dive** → редагувати → *Add another trigger* → **API** →
   *Generate token*. Скопіюй **URL** і **токен** (токен показують один раз).
3. Те саме для **Horizon daily digest**.

У чат їх не пиши.

## 2. Скрипт

1. Відкрий https://script.google.com → *New project*. Назви, наприклад, `Horizon bot`.
2. Видали весь код у `Code.gs` і встав вміст файлу `apps-script/Code.gs`
   з репозиторію. Збережи (💾).
3. ⚙️ *Project Settings* → унизу *Script Properties* → *Add script property*.
   Додай шість властивостей:
   - `TELEGRAM_BOT_TOKEN` — токен бота
   - `TELEGRAM_CHAT_ID` — твій chat ID
   - `ROUTINE_DEEP_URL`, `ROUTINE_DEEP_TOKEN` — з завдання *Horizon deep dive*
   - `ROUTINE_DIGEST_URL`, `ROUTINE_DIGEST_TOKEN` — з *Horizon daily digest*
4. Повернись у редактор, вгорі вибери функцію **setup** → *Run*.
   Google попросить дозволи (доступ до зовнішніх сервісів і тригерів):
   *Review permissions* → свій акаунт → *Advanced* → *Go to Horizon bot* → *Allow*.
5. Перевірка: напиши боту `/help`. Відповідь прийде протягом хвилини.

## Як це працює

- `poll()` запускається щохвилини, читає нові повідомлення від тебе
  (чужі ігнорує) і запускає потрібне завдання Claude.
- `/deep <тема>` → *Horizon deep dive*: Claude пушить запит, GitHub за 2–5 хв
  збирає дані за 30 днів, Claude пише бриф і надсилає в Telegram, на пошту, на сайт.
- `/news` → *Horizon daily digest* у денному режимі: новини з півночі, без тих,
  що вже були вранці.
- Ліміт: до 30 запусків на годину на завдання; кожен запуск витрачає ліміти підписки.
- Помилки видно в Apps Script → *Executions*.
- Вимкнути бота: Apps Script → *Triggers* (⏰) → видалити тригер `poll`.
