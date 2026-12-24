"""Lee el calendario de contribuciones del perfil.

Sale del calendario público (github.com/users/<login>/contributions), que es lo
que ve cualquier visitante bajo el README: el GITHUB_TOKEN del Action no ve las
contribuciones privadas y se queda corto. Si ese HTML cambia de formato, avisa por
stderr y usa el contributionCalendar de GraphQL para que el Action no se rompa."""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from html.parser import HTMLParser

LOGIN = "AleBrito124356"
CALENDAR_URL = f"https://github.com/users/{LOGIN}/contributions"
USER_AGENT = f"{LOGIN}-profile (+https://github.com/{LOGIN}/{LOGIN})"
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { weeks { contributionDays { date contributionCount } } } } } }"""


def http_get(url, data=None, headers=None, attempts=2, timeout=20):
    """GET/POST con reintento corto ante 429/5xx o cortes de red."""
    hdrs = {"User-Agent": USER_AGENT}
    hdrs.update(headers or {})
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == attempts:
                raise
        except OSError:  # URLError, timeout, conexión reseteada
            if attempt == attempts:
                raise
        time.sleep(2 * attempt)


def warn(msg):
    msg = " ".join(str(msg).split())
    print(f"WARNING: {msg}", file=sys.stderr)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::warning title=ciudad::{msg}")


class _CalendarParser(HTMLParser):
    """Recoge las celdas <td data-date id> del calendario, los <tool-tip for=id>
    con el texto "N contributions on …" y el encabezado con el total."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cells = {}  # id de la celda -> "YYYY-MM-DD"
        self.tips = {}  # id de la celda -> texto del tooltip
        self.heading = []
        self._tip_for = None
        self._tip_buf = []
        self._in_heading = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and a.get("data-date") and a.get("id"):
            self.cells[a["id"]] = a["data-date"]
        elif tag == "tool-tip" and a.get("for"):
            self._tip_for, self._tip_buf = a["for"], []
        elif tag == "h2" and a.get("id") == "js-contribution-activity-description":
            self._in_heading = True

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self._tip_for is not None:
            self.tips[self._tip_for] = " ".join("".join(self._tip_buf).split())
            self._tip_for = None
        elif tag == "h2":
            self._in_heading = False

    def handle_data(self, data):
        if self._tip_for is not None:
            self._tip_buf.append(data)
        if self._in_heading:
            self.heading.append(data)


_TIP = re.compile(r"^(No|[\d,]+) contributions? on\b", re.IGNORECASE)
_HEADING = re.compile(r"([\d,]+)\s+contributions?\b", re.IGNORECASE)


def parse_calendar(html):
    """{date: contribuciones}. Lanza ValueError si el formato no es el esperado,
    para que quien llama caiga al plan B en vez de publicar cifras falsas."""
    p = _CalendarParser()
    p.feed(html)
    p.close()
    if not p.cells:
        raise ValueError("el HTML no trae días (¿cambió el formato?)")
    days = {}
    for cell_id, iso in p.cells.items():
        text = p.tips.get(cell_id)
        m = _TIP.match(text or "")
        if not m:
            raise ValueError(f"tooltip inesperado para {iso}: {text!r}")
        n = m.group(1)
        days[date.fromisoformat(iso)] = 0 if n.lower() == "no" else int(n.replace(",", ""))
    heading = _HEADING.search(" ".join(p.heading))
    if heading and int(heading.group(1).replace(",", "")) != sum(days.values()):
        raise ValueError(
            f"la suma de los días ({sum(days.values())}) no cuadra con el encabezado ({heading.group(1)})"
        )
    return days


def public_calendar(start=None, end=None):
    url = CALENDAR_URL if start is None else f"{CALENDAR_URL}?from={start}&to={end}"
    raw = http_get(url, headers={"Accept": "text/html", "Accept-Language": "en-US,en;q=0.9"})
    return parse_calendar(raw.decode("utf-8"))


def graphql_calendar():
    raw = http_get(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    weeks = json.loads(raw)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {date.fromisoformat(d["date"]): d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def ultimo_ano():
    """{día: contribuciones} de los últimos doce meses, en orden."""
    try:
        dias = public_calendar()
    except Exception as exc:  # cualquier fallo de la lectura cae a GraphQL
        warn(f"no pude leer el calendario público ({exc}); uso GraphQL, que puede quedarse corto")
        dias = graphql_calendar()
    return dict(sorted(dias.items()))
