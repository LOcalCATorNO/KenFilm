#!/usr/bin/env python3
"""Validate and atomically publish a rights-cleared KenFilm stream manifest."""
import argparse
import json
import os
import pathlib
import tempfile
from urllib.parse import urlsplit

FILMS = [
  {
    "id": 1771,
    "title": "Первый мститель",
    "year": 2011
  },
  {
    "id": 1726,
    "title": "Железный человек",
    "year": 2008
  },
  {
    "id": 10138,
    "title": "Железный человек 2",
    "year": 2010
  },
  {
    "id": 1724,
    "title": "Невероятный Халк",
    "year": 2008
  },
  {
    "id": 10195,
    "title": "Тор",
    "year": 2011
  },
  {
    "id": 24428,
    "title": "Мстители",
    "year": 2012
  },
  {
    "id": 68721,
    "title": "Железный человек 3",
    "year": 2013
  },
  {
    "id": 76338,
    "title": "Тор 2: Царство тьмы",
    "year": 2013
  },
  {
    "id": 100402,
    "title": "Первый мститель: Другая война",
    "year": 2014
  },
  {
    "id": 118340,
    "title": "Стражи Галактики",
    "year": 2014
  },
  {
    "id": 99861,
    "title": "Мстители: Эра Альтрона",
    "year": 2015
  },
  {
    "id": 102899,
    "title": "Человек-муравей",
    "year": 2015
  },
  {
    "id": 299537,
    "title": "Капитан Марвел",
    "year": 2019
  },
  {
    "id": 283995,
    "title": "Стражи Галактики. Часть 2",
    "year": 2017
  },
  {
    "id": 271110,
    "title": "Первый мститель: Противостояние",
    "year": 2016
  },
  {
    "id": 284054,
    "title": "Чёрная пантера",
    "year": 2018
  },
  {
    "id": 315635,
    "title": "Человек-паук: Возвращение домой",
    "year": 2017
  },
  {
    "id": 284052,
    "title": "Доктор Стрэндж",
    "year": 2016
  },
  {
    "id": 284053,
    "title": "Тор: Рагнарёк",
    "year": 2017
  },
  {
    "id": 363088,
    "title": "Человек-муравей и Оса",
    "year": 2018
  },
  {
    "id": 299536,
    "title": "Мстители: Война бесконечности",
    "year": 2018
  },
  {
    "id": 299534,
    "title": "Мстители: Финал",
    "year": 2019
  },
  {
    "id": 429617,
    "title": "Человек-паук: Вдали от дома",
    "year": 2019
  },
  {
    "id": 497698,
    "title": "Чёрная вдова",
    "year": 2021
  },
  {
    "id": 566525,
    "title": "Шан-Чи и легенда десяти колец",
    "year": 2021
  },
  {
    "id": 634649,
    "title": "Человек-паук: Нет пути домой",
    "year": 2021
  },
  {
    "id": 453395,
    "title": "Доктор Стрэндж: В мультивселенной безумия",
    "year": 2022
  },
  {
    "id": 505642,
    "title": "Чёрная пантера: Ваканда навеки",
    "year": 2022
  },
  {
    "id": 616037,
    "title": "Тор: Любовь и гром",
    "year": 2022
  },
  {
    "id": 640146,
    "title": "Человек-муравей и Оса: Квантомания",
    "year": 2023
  },
  {
    "id": 447365,
    "title": "Стражи Галактики. Часть 3",
    "year": 2023
  },
  {
    "id": 609681,
    "title": "Капитан Марвел 2",
    "year": 2023
  },
  {
    "id": 822119,
    "title": "Капитан Америка: Новый мир",
    "year": 2025
  },
  {
    "id": 969681,
    "title": "Человек-паук: Совершенно новый день",
    "year": 2026
  }
]
IDS = {str(f["id"]): f for f in FILMS}
TARGET = pathlib.Path("/var/www/kenfilm/streams.json")

def https_url(value, label):
    if not isinstance(value, str) or any(c.isspace() for c in value):
        raise ValueError(f"{label}: expected an HTTPS URL")
    u = urlsplit(value)
    if u.scheme != "https" or not u.hostname or u.username or u.password:
        raise ValueError(f"{label}: expected HTTPS without embedded credentials")
    return value

def unique_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result

def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Expected an object keyed by TMDB ID")
    clean = {}
    for id_, entry in data.items():
        if id_ not in IDS:
            raise ValueError(f"Unknown film ID: {id_}")
        if not isinstance(entry, dict):
            raise ValueError(f"{id_}: expected an object")
        if entry.get("type") not in ("hls", "mp4"):
            raise ValueError(f"{id_}: type must be hls or mp4")
        item = {"type": entry["type"], "url": https_url(entry.get("url"), id_)}
        subtitles = entry.get("subtitles", [])
        if not isinstance(subtitles, list) or len(subtitles) > 32:
            raise ValueError(f"{id_}: invalid subtitles")
        tracks = []
        for s in subtitles:
            if not isinstance(s, dict):
                raise ValueError(f"{id_}: invalid subtitle track")
            lang = s.get("lang")
            if not isinstance(lang, str) or not lang or len(lang) > 30:
                raise ValueError(f"{id_}: invalid subtitle language")
            label = s.get("label", lang)
            if not isinstance(label, str) or len(label) > 100:
                raise ValueError(f"{id_}: invalid subtitle label")
            tracks.append({"lang": lang, "label": label,
                           "url": https_url(s.get("url"), f"{id_} subtitle")})
        if tracks:
            item["subtitles"] = tracks
        clean[id_] = item
    return clean

def read(path):
    with open(path, encoding="utf-8") as f:
        return validate(json.load(f, object_pairs_hook=unique_pairs))

def status(data):
    print(f"Configured: {len(data)}/{len(IDS)}")
    for film in FILMS:
        key = str(film["id"])
        entry = data.get(key)
        state = entry["type"].upper() if entry else "MISSING"
        print(f'{state:7} {key:>7}  {film["title"]} ({film["year"]})')

def publish(data, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".streams-", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(data, out, ensure_ascii=False, indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
            os.fchmod(out.fileno(), 0o644)
        os.replace(name, target)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=pathlib.Path, default=TARGET)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    check = sub.add_parser("validate")
    check.add_argument("manifest", type=pathlib.Path)
    install = sub.add_parser("publish")
    install.add_argument("manifest", type=pathlib.Path)
    install.add_argument("--rights-confirmed", action="store_true", required=True,
                         help="Confirm authorization to distribute every listed stream.")
    install.add_argument("--allow-empty", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "status":
            status(read(args.target))
        else:
            data = read(args.manifest)
            if args.command == "publish":
                if not data and not args.allow_empty:
                    raise ValueError("Refusing to overwrite with an empty manifest")
                publish(data, args.target)
            status(data)
    except (OSError, ValueError) as error:
        parser.exit(1, f"ERROR: {error}\n")

if __name__ == "__main__":
    main()
