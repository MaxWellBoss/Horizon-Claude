// Horizon bot webhook — a free Cloudflare Worker.
// Telegram sends each message here at once; the Worker answers Max and
// starts the right Claude task through its API trigger (no GitHub polling).
//
// Commands (only from TELEGRAM_CHAT_ID):
//   /deep <topic>   (also "розбір: <topic>", "deep: <topic>")  -> Horizon deep dive task
//   /news                                                      -> Horizon daily digest task, intraday mode
//   /help, /start                                              -> help
// Everything else is ignored.
//
// Secrets (Worker → Settings → Variables and Secrets):
//   TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, WEBHOOK_SECRET,
//   ROUTINE_DEEP_URL, ROUTINE_DEEP_TOKEN, ROUTINE_DIGEST_URL, ROUTINE_DIGEST_TOKEN

const HELP = [
  "Horizon bot",
  "",
  "/deep <тема> — розбір теми за останні 30 днів, бриф за ~20–30 хв.",
  "  наприклад: /deep spec-driven development",
  "  тему краще писати англійською.",
  "/news — свіжі новини за сьогодні (денний випуск), ~20–30 хв.",
].join("\n");

export default {
  async fetch(request, env) {
    if (request.method !== "POST") return new Response("Horizon bot webhook is running");
    if (request.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.WEBHOOK_SECRET) {
      return new Response("forbidden", { status: 403 });
    }
    let update;
    try { update = await request.json(); } catch { return new Response("ok"); }
    const msg = update.message;
    // Always answer 200, or Telegram keeps re-sending the same update.
    if (!msg || String(msg.chat?.id) !== String(env.TELEGRAM_CHAT_ID)) return new Response("ok");
    const text = (msg.text || "").trim();

    const reply = (t) => fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text: t, disable_web_page_preview: true }),
    });
    const fire = (url, token, body) => fetch(url, {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${token}`,
        "anthropic-version": "2026-10-21",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ text: body }),
    });

    if (/^\/(help|start)\b/i.test(text)) { await reply(HELP); return new Response("ok"); }

    if (/^\/news\b/i.test(text)) {
      const r = await fire(env.ROUTINE_DIGEST_URL, env.ROUTINE_DIGEST_TOKEN,
        "INTRADAY: Max asked for fresh news now via the Telegram bot. Follow the 'Intraday run' section of ROUTINE.md.");
      await reply(r.ok ? "Збираю свіжі новини за сьогодні. Денний випуск прийде за ~20–30 хв."
                       : `Не вдалося запустити збір (помилка ${r.status}). Спробуй ще раз пізніше.`);
      return new Response("ok");
    }

    let m = text.match(/^\/deep(?:@\w+)?\s*([\s\S]*)$/i)
         || text.match(/^(?:deep(?:\s*dive)?|розбір)\s*[:\-]\s*([\s\S]+)$/i);
    if (m) {
      const topic = (m[1] || "").split("\n")[0].trim().slice(0, 200);
      if (!topic) { await reply("Напиши тему після команди, наприклад: /deep AI agents in banking"); return new Response("ok"); }
      const r = await fire(env.ROUTINE_DEEP_URL, env.ROUTINE_DEEP_TOKEN, `Topic: ${topic}\n(requested via the Telegram bot)`);
      await reply(r.ok ? `Прийнято: ${topic}\nЗбираю дані за 30 днів і пишу бриф, прийде за ~20–30 хв.`
                       : `Не вдалося запустити розбір (помилка ${r.status}). Спробуй ще раз пізніше.`);
      return new Response("ok");
    }
    return new Response("ok"); // not a command: stay silent
  },
};
