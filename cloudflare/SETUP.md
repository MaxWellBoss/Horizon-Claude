# Миттєвий бот: налаштування (≈20 хвилин, один раз)

Після цього бот реагує на `/deep` і `/news` одразу, а бриф або денний випуск
приходить, щойно готовий (~20–30 хв). GitHub більше не треба чекати.

## 1. Токени API-запуску для двох завдань Claude

1. Відкрий https://claude.ai/code/routines
2. Відкрий завдання **Horizon deep dive** → *Add another trigger* → **API** →
   *Generate token*. Скопіюй **URL** і **токен** (токен показують один раз).
3. Те саме для **Horizon daily digest**.

У тебе 4 значення: `DEEP_URL`, `DEEP_TOKEN`, `DIGEST_URL`, `DIGEST_TOKEN`.
У чат їх не пиши.

## 2. GitHub Secrets (запасний шлях через GitHub)

Repo → *Settings → Secrets and variables → Actions → New repository secret*:
- `ROUTINE_DEEP_URL` = DEEP_URL
- `ROUTINE_DEEP_TOKEN` = DEEP_TOKEN

## 3. Cloudflare Worker (безкоштовно)

1. Зареєструйся на https://dash.cloudflare.com (Free план).
2. *Workers & Pages → Create → Create Worker* → назва `horizon-bot` → *Deploy*.
3. *Edit code* → заміни весь код вмістом файлу `cloudflare/worker.js` з репозиторію → *Deploy*.
4. *Settings → Variables and Secrets* → додай як **Secret**:
   - `TELEGRAM_BOT_TOKEN` — токен бота
   - `TELEGRAM_CHAT_ID` — твій chat ID
   - `WEBHOOK_SECRET` — будь-який довгий випадковий рядок (латиниця і цифри), придумай сам
   - `ROUTINE_DEEP_URL`, `ROUTINE_DEEP_TOKEN`, `ROUTINE_DIGEST_URL`, `ROUTINE_DIGEST_TOKEN`
5. Скопіюй адресу Worker, вигляду `https://horizon-bot.<твій-піддомен>.workers.dev`.

## 4. Підключи бота до Worker

Відкрий у браузері (підстав свої значення):

```
https://api.telegram.org/bot<TELEGRAM_BOT_TOKEN>/setWebhook?url=<АДРЕСА_WORKER>&secret_token=<WEBHOOK_SECRET>
```

Має відповісти `"ok":true`. Перевірка: напиши боту `/help`.

## Як це працює

- `/deep <тема>` → Worker одразу відповідає і запускає *Horizon deep dive*.
  Claude пушить запит, GitHub за 2–5 хв збирає дані за 30 днів, Claude пише
  бриф і надсилає в Telegram, на пошту і на сайт.
- `/news` → Worker запускає *Horizon daily digest* у денному режимі: свіжі
  новини з півночі, без тих, що вже були в ранковому дайджесті.
- Ліміт: до 30 запусків на годину на одне завдання. Кожен запуск витрачає
  ліміти підписки.
- Повернути старий режим (GitHub опитує бота):
  `https://api.telegram.org/bot<TOKEN>/deleteWebhook`
