---
title: "Розбір: spec-driven development"
---

# Розбір: spec-driven development

*Останні 30 днів · згенеровано 07.12.2026*

**Коротко:**
- Тема більше академічна й інструментальна, ніж вірусна: найсильніший сигнал — 20 балів на Hacker News і 15–16 реакцій на dev.to. Загальний сигнал слабкий. [Hacker News](https://github.com/waywardgeek/ensemble)
- Практики сперечаються, чи SDD — «новий waterfall», чи шлях до надійних агентів. [dev.to](https://dev.to/zyxist/spec-driven-development-the-new-waterfall-and-its-a-good-thing-4fm5)
- Академія активно вивчає SDD: нова робота аналізує, як його використовують насправді, а не як радять вендори. [arXiv](https://arxiv.org/abs/2608.25202v5)
- Реальні проєкти починають піти в SDD: пілот у Dify, гайди та шаблони в репозиторіях. [GitHub](https://github.com/langgenius/dify/issues/47602)
- Тема доходить до керівників: Michael Dell згадав «spec-driven design» як зміну за останній рік. [Colossus](https://colossus.com/built-to-keep-changing)

### «Новий waterfall» чи так і треба
Автор на dev.to майже рік працює з агентним кодингом і Spec-Driven Development та називає SDD новим waterfall, і що це добре: специфікація, план і задачі пишуться до того, як агент почне кодити. Це думка автора, його власний досвід. У тому ж ключі — переказ виступу про перехід від vibe coding до SDD з Kiro IDE від AWS.
*Сигнал:* dev.to 15 реакцій і 16 коментарів (перший пост), 10 реакцій (Kiro).
- [Spec-Driven Development: The New Waterfall](https://dev.to/zyxist/spec-driven-development-the-new-waterfall-and-its-a-good-thing-4fm5)
- [From Vibe Coding to Spec-Driven Development with Kiro IDE](https://dev.to/aws-builders/from-vibe-coding-to-spec-driven-development-with-kiro-ide-from-aws-jh3)

### Контраргумент: «development-driven specs»
Пост на Hacker News (проєкт ensemble) каже протилежне: специфікацію не пишуть наперед, а вдосконалюють, спостерігаючи за міркуванням LLM, поки агент не «з першого разу» зробить правильно. У коментарях автор також описує, що для legacy-фреймворку довелось обвішати агента скілами та інструментами, так що вийшов harness під конкретний проєкт. Це думка практика, а не дослідження.
*Сигнал:* Hacker News 20 балів, 26 коментарів.
- [ensemble (GitHub)](https://github.com/waywardgeek/ensemble)

### Скільки коштує SDD у токенах
Пост AWS Builders веде покроковий журнал вартості AI-розробки у Kiro: де саме йдуть ліміти використання. Це власний звіт автора; висновки про загальну вартість із нього робити не можна.
*Сигнал:* dev.to 14 реакцій, 6 коментарів.
- [Where the AI development cost really goes](https://dev.to/aws-builders/where-the-ai-development-cost-really-goes-a-step-by-step-log-from-kiros-spec-driven-workflow-49ic)

### Що кажуть дослідження
Одна робота (тематичний аналіз) вивчає SDD «як є на практиці», бо докази раніше йшли переважно від вендорів. Інші: EPIC Framework (практики пишуть «must» замість «should», бо агент може вважати «should» необов'язковим), Constitutional SDD (безпекові принципи у шарі специфікації), Spec Kit Agents (мультиагентний конвеєр проти «context blindness» у великих репозиторіях), а також порівняння фреймворків за трасованістю вимог до коду. Це препринти, не рецензовані результати.
*Сигнал:* arXiv, 7 робіт за 2026 рік; метрик залучення немає.
- [SDD as Prescribed and as Practiced](https://arxiv.org/abs/2608.25202v5)
- [The EPIC Framework](https://arxiv.org/abs/2610.07534v1)
- [Spec Kit Agents](https://arxiv.org/abs/2604.05278v1)
- [Constitutional SDD](https://arxiv.org/abs/2602.02584v1)
- [Citation Discipline in SDD](https://arxiv.org/abs/2606.30689v1)

### Упровадження в репозиторіях
У Dify відкрито issue з пілотом SDD: рецензент має бачити обіцяну поведінку без читання реалізації, а окремий виконавець — відтворити її зі специфікацій. Інші приклади: GitHub Spec Kit як база для агента agent-sidd (issues про constitution для проєкту), гайд і шаблони в стилі Kiro з EARS-шпаргалкою, документований цикл «spec, tests, plan review, verify». Також навчальні курси на GitHub. Більшість — дрібні проєкти з 0–2 реакціями.
*Сигнал:* GitHub, переважно 0–2 реакції, коментарі до 44 (навчальні issues).
- [Dify: Towards spec-driven development](https://github.com/langgenius/dify/issues/47602)
- [agent-sidd: SiDD leads a spec-driven development session](https://github.com/ServerlessOpsIO/agent-sidd/issues/7)
- [Add spec-driven development guide and templates](https://github.com/cwarloe/lessons-learned/pull/3)
- [Document the spec-driven development loop](https://github.com/yokesh-ks/ingenious/pull/349)

### Увага топ-менеджменту
В інтерв'ю Invest Like the Best Michael Dell серед змін за останній рік називає перехід до «spec-driven design». Це один побіжний згад, а не оцінка підходу.
*Сигнал:* подкаст, без метрик.
- [Colossus: Michael Dell](https://colossus.com/built-to-keep-changing)

**Що це означає:** SDD закріплюється як спільна лексика, а не як перевірена практика: дослідження й інструменти (Spec Kit, Kiro) є, а незалежних доказів ефекту мало, і самі практики розходяться. Для IT-послуг це можливість запропонувати клієнтам процес специфікацій, constitution-правил і перевірки для агентного кодингу, але варто спершу випробувати на пілоті (як Dify), порахувати токени й відстежити, чи не повертається waterfall. Дані слабкі: Reddit і YouTube не спрацювали, тож картина зміщена до dev.to, GitHub та arXiv.

*Джерела, що спрацювали: arxiv, devto, dripstack, github, hackernews. Не спрацювали: reddit, youtube, grounding; techmeme без результатів.*
