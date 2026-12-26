"""Noticias de Arch Linux y fecha de la última actualización completa."""

import re
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from email.utils import parsedate_to_datetime

FEED = "https://archlinux.org/feeds/news/"
PACMAN_LOG = "/var/log/pacman.log"
_UPGRADE = re.compile(r"^\[([0-9T:+-]+)\] \[PACMAN\] starting full system upgrade")


@dataclass
class News:
    title: str
    date: datetime
    link: str


def parse_feed(data, limit=5):
    items = []
    for item in ET.fromstring(data).iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        try:
            date = parsedate_to_datetime(item.findtext("pubDate") or "")
        except (TypeError, ValueError):
            continue
        # Solo se abren enlaces del sitio oficial.
        if title and date.tzinfo and link.startswith("https://archlinux.org/"):
            items.append(News(title, date, link))
    return sorted(items, key=lambda n: n.date, reverse=True)[:limit]


def fetch():
    request = urllib.request.Request(FEED, headers={"User-Agent": "wiwios-manager"})
    with urllib.request.urlopen(request, timeout=10) as response:
        return parse_feed(response.read(2 * 1024 * 1024))


def last_upgrade(log=PACMAN_LOG):
    """Fecha del último `pacman -Syu` según el registro, o None."""
    last = None
    try:
        with open(log, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                match = _UPGRADE.match(line)
                if match:
                    last = match.group(1)
        date = datetime.fromisoformat(last) if last else None
        return date if date and date.tzinfo else None
    except (OSError, ValueError):
        return None
