/**
 * Horizon Telegram bot — Google Apps Script (free, runs in your Google account).
 *
 * Every minute Google runs poll(): it reads new messages sent to the bot and
 * starts the right Claude task through its API trigger.
 *
 * Commands (only from TELEGRAM_CHAT_ID):
 *   /deep <topic>  (also "розбір: <topic>", "deep: <topic>") -> Horizon deep dive task
 *   /news                                                     -> Horizon daily digest task, intraday mode
 *   /help, /start                                             -> help
 * Everything else is ignored.
 *
 * Script properties (Project Settings → Script Properties):
 *   TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID,
 *   ROUTINE_DEEP_URL, ROUTINE_DEEP_TOKEN, ROUTINE_DIGEST_URL, ROUTINE_DIGEST_TOKEN
 *
 * Setup: run setup() once (it asks for permissions and creates the 1-minute trigger).
 */

var HELP = [
  'Horizon bot',
  '',
  '/deep <тема> — розбір теми за останні 30 днів, бриф за ~20–30 хв.',
  '  наприклад: /deep spec-driven development',
  '  тему краще писати англійською.',
  '/news — свіжі новини за сьогодні (денний випуск), ~20–30 хв.',
].join('\n');

function props_() { return PropertiesService.getScriptProperties(); }

/** Run once by hand. */
function setup() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('poll').timeBased().everyMinutes(1).create();
  // Skip messages sent before setup, so old ones do not start tasks.
  var updates = tg_('getUpdates', { timeout: 0 });
  if (updates.ok && updates.result.length) {
    props_().setProperty('OFFSET', String(updates.result[updates.result.length - 1].update_id + 1));
  }
  Logger.log('Setup done: poll() runs every minute.');
}

/** Called every minute by the trigger. */
function poll() {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return; // the previous run is still busy
  try {
    var offset = Number(props_().getProperty('OFFSET') || 0);
    var res = tg_('getUpdates', { offset: offset, timeout: 0 });
    if (!res.ok) { Logger.log('getUpdates failed: ' + JSON.stringify(res)); return; }
    res.result.forEach(function (u) {
      // Save the offset first, so a failing message is never handled twice.
      offset = Math.max(offset, u.update_id + 1);
      props_().setProperty('OFFSET', String(offset));
      try { handle_(u.message); } catch (e) { Logger.log('handle failed: ' + e); }
    });
  } finally {
    lock.releaseLock();
  }
}

function handle_(msg) {
  var p = props_();
  if (!msg || String(msg.chat && msg.chat.id) !== String(p.getProperty('TELEGRAM_CHAT_ID'))) return;
  var text = String(msg.text || '').trim();

  if (/^\/(help|start)\b/i.test(text)) { reply_(HELP); return; }

  if (/^\/news\b/i.test(text)) {
    var code = fire_(p.getProperty('ROUTINE_DIGEST_URL'), p.getProperty('ROUTINE_DIGEST_TOKEN'),
      "INTRADAY: Max asked for fresh news now via the Telegram bot. Follow the 'Intraday run' section of ROUTINE.md.");
    reply_(code === 200 ? 'Збираю свіжі новини за сьогодні. Денний випуск прийде за ~20–30 хв.'
                        : 'Не вдалося запустити збір (помилка ' + code + '). Спробуй ще раз пізніше.');
    return;
  }

  var m = text.match(/^\/deep(?:@\w+)?\s*([\s\S]*)$/i) ||
          text.match(/^(?:deep(?:\s*dive)?|розбір)\s*[:\-]\s*([\s\S]+)$/i);
  if (m) {
    var topic = String(m[1] || '').split('\n')[0].trim().slice(0, 200);
    if (!topic) { reply_('Напиши тему після команди, наприклад: /deep AI agents in banking'); return; }
    var c = fire_(p.getProperty('ROUTINE_DEEP_URL'), p.getProperty('ROUTINE_DEEP_TOKEN'),
      'Topic: ' + topic + '\n(requested via the Telegram bot)');
    reply_(c === 200 ? 'Прийнято: ' + topic + '\nЗбираю дані за 30 днів і пишу бриф, прийде за ~20–30 хв.'
                     : 'Не вдалося запустити розбір (помилка ' + c + '). Спробуй ще раз пізніше.');
  }
  // anything else: stay silent
}

function tg_(method, payload) {
  var token = props_().getProperty('TELEGRAM_BOT_TOKEN');
  var r = UrlFetchApp.fetch('https://api.telegram.org/bot' + token + '/' + method, {
    method: 'post', contentType: 'application/json', payload: JSON.stringify(payload || {}),
    muteHttpExceptions: true,
  });
  return JSON.parse(r.getContentText());
}

function reply_(text) {
  tg_('sendMessage', { chat_id: props_().getProperty('TELEGRAM_CHAT_ID'), text: text,
                       disable_web_page_preview: true });
}

function fire_(url, token, text) {
  var r = UrlFetchApp.fetch(url, {
    method: 'post',
    contentType: 'application/json',
    headers: { 'Authorization': 'Bearer ' + token, 'anthropic-version': '2026-10-21' },
    payload: JSON.stringify({ text: text }),
    muteHttpExceptions: true,
  });
  var code = r.getResponseCode();
  if (code !== 200) Logger.log('fire failed ' + code + ': ' + r.getContentText().slice(0, 300));
  return code;
}
