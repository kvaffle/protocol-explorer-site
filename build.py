"""Rebuild the site from notes. Requires Python 3 and Pandoc."""
from html import escape
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
SECTIONS = [
    ("access", "Подключение к сети", "Ethernet, Wi-Fi и получение сетевых настроек."),
    ("network", "Адресация и маршрутизация", "IP-адреса, выбор маршрута и диагностика."),
    ("names-time", "Имена и время", "Поиск адресов по имени, проверка DNS и точное время."),
    ("web-transport", "Транспорт и веб", "Доставка данных, веб-запросы и шифрование."),
    ("media", "Звонки и трансляции", "Сигнализация, видеозвонки и публикация потоков."),
    ("services", "Почта, файлы и команды", "Обмен письмами, работа с файлами и удалённый доступ."),
    ("intermediaries", "Прокси и VPN", "Сетевые посредники и защищённые туннели."),
]
SOURCE = "https://protocol-explorer-alpha.vercel.app/"
DIAGRAM = (
    '<ol class="flow" aria-label="Последовательность открытия страницы">'
    '<li><b>DNS</b><span>Найти адрес</span></li>'
    '<li><b>TCP</b><span>Установить связь</span></li>'
    '<li><b>TLS</b><span>Защитить обмен</span></li>'
    '<li><b>HTTP</b><span>Получить ответ</span></li></ol>'
)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def page(path, title, content, depth=1, script=""):
    prefix = "../" * depth
    destination = ROOT / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    nav = ("catalog", "Сквозной пример")
    destination.write_text(f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Учебный справочник по сетевым протоколам на основе Protocol Explorer.">
  <title>{escape(title)} · Сеть по шагам</title>
  <link rel="stylesheet" href="{prefix}assets/styles.css">
{script}
</head>
<body>
  <a class="skip" href="#main">К содержанию</a>
  <header class="top">
    <div class="shell top-inner">
      <a class="brand" href="{prefix}index.html"><span class="brand-mark" aria-hidden="true"></span>Сеть по шагам</a>
      <nav aria-label="Основная навигация">
        <a href="{prefix}index.html#{nav[0]}">Каталог</a>
        <a href="{prefix}sections/web-page.html">{nav[1]}</a>
      </nav>
    </div>
  </header>
  <main id="main" class="shell">{content}</main>
  <footer class="foot shell"><span>Сеть по шагам</span><a href="{SOURCE}">Материалы Protocol Explorer</a></footer>
</body>
</html>
""", encoding="utf-8")


def title_block(title, intro):
    return f'<h1>{escape(title)}</h1><p class="intro">{escape(intro)}</p>'


def protocol_link(name, base):
    return f'<a href="{base}{slug(name)}.html">{escape(name)}</a>'


def crumbs(*items):
    links = ['<a href="../index.html">Главная</a>']
    links.extend(f'<a href="{href}">{escape(label)}</a>' for href, label in items)
    return '<nav class="crumbs" aria-label="Путь к странице">' + '<span aria-hidden="true">/</span>'.join(links) + '</nav>'


def convert(markdown):
    markdown = re.sub(r'\]\(\.\./README\.md\)', '](../index.html)', markdown)
    markdown = re.sub(r'\]\(([\w-]+)\.md\)', r'](\1.html)', markdown)
    markdown = re.sub(r'```mermaid\n.*?\n```', DIAGRAM, markdown, flags=re.S)
    return subprocess.run(
        ["pandoc", "-f", "gfm+raw_html", "-t", "html5"],
        input=markdown, text=True, capture_output=True, check=True,
    ).stdout


index_sections = []
for key, title, intro in SECTIONS:
    source = (ROOT / "notes" / f"{key}.md").read_text(encoding="utf-8")
    heading, _, body = source.partition("\n\n")
    full_title = heading.removeprefix("# ")
    before, _, table_and_after = body.partition("| Тема на сайте |")
    table, _, after = table_and_after.partition("\n\n")
    entries = [tuple(part.strip() for part in line.strip("|").split("|"))
               for line in table.splitlines()[2:] if line.startswith("|")]
    assert entries and all(len(entry) == 3 for entry in entries), key
    links = "".join(
        f'<li><h2>{protocol_link(name, "../protocols/")}</h2><p>{escape(purpose)}</p></li>'
        for name, purpose, _ in entries
    )
    section_content = (
        crumbs() + title_block(full_title, before.strip()) +
        f'<ul class="topic-grid">{links}</ul><div class="reading">{convert(after)}</div>'
    )
    page(f"sections/{key}.html", full_title, section_content)
    topics = "".join(f'<li>{protocol_link(name, "protocols/")}</li>' for name, _, _ in entries)
    index_sections.append(
        f'<article class="card" data-section><h3><a href="sections/{key}.html">{escape(title)}</a></h3>'
        f'<p>{escape(intro)}</p><ul class="chips">{topics}</ul></article>'
    )
    for name, purpose, scenario in entries:
        others = "".join(f'<li>{protocol_link(other, "")}</li>' for other, _, _ in entries if other != name)
        detail = (
            crumbs((f"../sections/{key}.html", title)) + title_block(name, purpose) +
            f'<section class="lesson"><h2>Что показывает симулятор</h2><p>{escape(scenario)}</p></section>'
            f'<section class="related"><h2>Другие темы раздела</h2><ul class="chips">{others}</ul></section>'
            f'<nav class="actions" aria-label="Продолжение чтения"><a class="button secondary" href="../sections/{key}.html">Вернуться в раздел</a>'
            f'<a class="button secondary" href="{SOURCE}">Открыть симулятор</a></nav>'
        )
        page(f"protocols/{slug(name)}.html", name, detail)

walkthrough = (ROOT / "notes/web-page.md").read_text(encoding="utf-8")
title, _, body = walkthrough.partition("\n\n")
page("sections/web-page.html", title[2:], crumbs() + f'<article class="reading walkthrough">{convert(walkthrough)}</article>')

home = f"""
<section class="hero">
  <div class="hero-copy">
    <p class="kicker">Справочник по сетевым протоколам</p>
    <h1>Как работает<br>интернет<span>.</span></h1>
    <p>39 тем о том, как устройства подключаются к сети, находят друг друга и обмениваются данными.</p>
    <a class="button" href="#catalog">Открыть каталог</a>
  </div>
  <div class="hero-map">
    <h2>Путь веб-запроса</h2>
    <ol aria-label="Протоколы веб-запроса">
      <li><a href="protocols/dns.html"><b>DNS</b><span>Имя → IP-адрес</span></a></li>
      <li><a href="protocols/tcp.html"><b>TCP</b><span>Соединение</span></a></li>
      <li><a href="protocols/tls-ssl.html"><b>TLS</b><span>Шифрование</span></a></li>
      <li><a href="protocols/http.html"><b>HTTP</b><span>Запрос и ответ</span></a></li>
    </ol>
    <a class="map-link" href="sections/web-page.html">Разобрать весь сценарий</a>
  </div>
</section>
<section class="catalog" id="catalog">
  <div class="catalog-heading">
    <h2>Каталог протоколов</h2>
    <div class="search" hidden>
      <label for="filter">Поиск по каталогу</label>
      <input id="filter" type="search" placeholder="Например, DNS или QUIC">
    </div>
  </div>
  <p id="status" role="status" hidden></p>
  <div class="cards">{''.join(index_sections)}</div>
</section>
"""
page("index.html", "Как работает интернет", home, depth=0, script='<script defer src="assets/search.js"></script>')
