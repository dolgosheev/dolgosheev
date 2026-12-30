#!/usr/bin/env python3
"""Карточка статистики для профиля: card-ru.svg и card-en.svg.

Цифры берутся из GitHub (GraphQL) под токеном из переменной GH_TOKEN.
Запускается раз в сутки из .github/workflows/card.yml; локально: GH_TOKEN=$(gh auth token) python3 card.py
"""
import datetime, json, os, urllib.request

LOGIN = "dolgosheev"
SINCE = 2006  # год начала работы в разработке


def ask(query):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": "bearer " + os.environ["GH_TOKEN"], "User-Agent": "profile-card"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        answer = json.load(r)
    if answer.get("errors"):
        raise SystemExit("GitHub ответил ошибкой: %s" % answer["errors"])
    return answer["data"]["user"]


def load():
    now = datetime.datetime.now(datetime.timezone.utc)
    head = ask('{ user(login: "%s") { createdAt contributionsCollection { contributionCalendar { totalContributions } } } }' % LOGIN)
    first = int(head["createdAt"][:4])
    years = " ".join(
        'y%d: contributionsCollection(from: "%d-01-01T00:00:00Z", to: "%d-12-31T23:59:59Z") { contributionCalendar { totalContributions } }' % (y, y, y)
        for y in range(first, now.year + 1)
    )
    per_year = ask('{ user(login: "%s") { %s } }' % (LOGIN, years))
    calendar = head["contributionsCollection"]["contributionCalendar"]
    return {
        "year": calendar["totalContributions"],
                "total": sum(v["contributionCalendar"]["totalContributions"] for v in per_year.values()),
        "first": first,
    }


def num(n):
    return "{:,}".format(n).replace(",", "\u202f")  # узкий неразрывный пробел между разрядами


def card(d, text):
    W, H, pad = 840, 132, 28
    font = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
    tiles = [(text["since"], text["since_label"]), (num(d["year"]), text["year_label"]), (num(d["total"]), text["total_label"] % d["first"])]
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, H, W, H, text["title"]),
        "<title>%s</title>" % text["title"],
        '<rect x="0.5" y="0.5" width="%d" height="%d" rx="12" fill="#0d1117" stroke="#30363d"/>' % (W - 1, H - 1),
    ]
    step = (W - 2 * pad) / 3
    for i, (big, label) in enumerate(tiles):
        x = pad + i * step
        out.append('<text x="%.0f" y="72" font-family="%s" font-size="40" font-weight="700" fill="#e6edf3">%s</text>' % (x, font, big))
        out.append('<text x="%.0f" y="100" font-family="%s" font-size="15" fill="#8b949e">%s</text>' % (x, font, label))
    out.append("</svg>")
    return "\n".join(out) + "\n"


TEXT = {
    "ru": {"title": "Статистика", "since": "с %d" % SINCE, "since_label": "в разработке", "year_label": "действий на GitHub за год",
           "total_label": "всего с %d года"},
    "en": {"title": "Statistics", "since": "since %d" % SINCE, "since_label": "in software development", "year_label": "GitHub contributions in the last year",
           "total_label": "total since %d"},
}

if __name__ == "__main__":
    data = load()
    for lang, text in TEXT.items():
        with open("card-%s.svg" % lang, "w", encoding="utf-8") as f:
            f.write(card(data, text))
    print("за год %d, всего %d с %d" % (data["year"], data["total"], data["first"]))
