"""Pick today's joke and playful-prediction format and theme.

  python3 scripts/fun_pick.py [YYYY-MM-DD] [--intraday]

Rotates by the day of the year and skips formats and themes used in the last
10 rows of data/fun.csv. Prints the picks and the last 10 jokes/predictions,
so the new ones do not repeat a punchline or an image.
"""

import csv
import sys
from datetime import date
from pathlib import Path

JOKE_FORMATS = [
    "каламбур, гра слів, яка працює саме українською",
    "абсурдний one-liner",
    "діалог із двох реплік",
    "«Чому…? — Бо…»",
    "антижарт з несподівано буквальним фіналом",
    "коротке оголошення або вивіска",
    "двовірш із римою",
    "«історичний факт» з кумедним поворотом (явно вигаданий)",
    "спостереження про звичайне життя",
    "розмова тварин або предметів",
]
PRED_FORMATS = [
    "печиво з передбаченням",
    "гороскоп в одному рядку (для всіх знаків одразу)",
    "народна прикмета",
    "прогноз погоди для настрою",
    "коментар спортивного коментатора про ваш день",
    "лист із майбутнього",
    "пророцтво старовинним стилем",
    "підказка навігатора",
]
THEMES = [
    "кухня і їжа", "тварини", "подорожі й транспорт", "погода і пори року",
    "спорт", "музика", "кіно і книжки", "історія", "космос і наука", "мови і слова",
    "сад і рослини", "дім і побут", "кава і чай", "діти й батьки",
    "мистецтво і музеї", "міста світу",
]
FUN = Path("data/fun.csv")


def key(text):
    """Compare by the first words only: the log sometimes has a shortened or
    reworded name ("історичний факт" without its bracket)."""
    return " ".join(str(text or "").lower().replace("«", "").replace("»", "").split()[:2])


def pick(options, start, used):
    used = {key(u) for u in used if u}
    for k in range(len(options)):
        cand = options[(start + k) % len(options)]
        if key(cand) not in used:
            return cand
    return options[start % len(options)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    day = date.fromisoformat(args[0]) if args else date.today()
    n = day.timetuple().tm_yday + (1 if "--intraday" in sys.argv else 0)
    rows = list(csv.DictReader(FUN.open(encoding="utf-8"))) if FUN.exists() else []
    last = rows[-10:]
    used_fmt = {r.get("joke_format") for r in last} | {r.get("pred_format") for r in last}
    used_theme = {r.get("joke_theme") for r in last} | {r.get("pred_theme") for r in last}
    jf = pick(JOKE_FORMATS, n, used_fmt)
    jt = pick(THEMES, n * 3, used_theme)
    pf = pick(PRED_FORMATS, n, used_fmt)
    pt = pick(THEMES, n * 7 + 5, used_theme | {jt})
    print(f"Жарт дня: формат «{jf}», тема «{jt}»")
    print(f"Передбачення дня: формат «{pf}», тема «{pt}»")
    print("\nOn the last 10 rows (do not repeat their punchlines or images):")
    for r in last:
        print(f"- {r.get('date')}: {r.get('joke', '')[:120]} | {r.get('prediction', '')[:100]}")
    if not FUN.exists():
        print("\n(data/fun.csv is missing: create it with the header "
              "date,joke_format,joke_theme,pred_format,pred_theme,joke,prediction)")


if __name__ == "__main__":
    main()
