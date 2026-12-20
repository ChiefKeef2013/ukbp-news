"""Экспорт сайта в статическую версию для GitHub Pages.

Генерирует папку docs/: index.html (лента с клиентским поиском и фильтрами),
страницы всех новостей news/<slug>/index.html и копию static/.
"""

import json
import re
import shutil
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.test import Client
from django.urls import reverse

from news.models import Article


def rewrite_html(html, depth, repo_url=None):
    """Переводит корневые ссылки Django в относительные пути для GitHub Pages."""
    prefix = "../" * depth
    html = re.sub(r'\sdata-copy-url="[^"]*"', "", html)
    html = html.replace('href="/static/', f'href="{prefix}static/')
    html = html.replace('src="/static/', f'src="{prefix}static/')
    html = html.replace('action="/"', f'action="{prefix}index.html"')
    if repo_url:
        html = html.replace(
            '<a href="/admin/">Управление контентом</a>',
            f'<a href="{repo_url}" rel="noopener">Исходный код</a>',
        )
    else:
        html = html.replace('<a href="/admin/">Управление контентом</a>', "")
    html = re.sub(
        r'href="/news/([a-z0-9\-]+)/"',
        lambda m: f'href="{prefix}news/{m.group(1)}/index.html"',
        html,
    )
    html = re.sub(
        r'href="/\?category=([a-z0-9\-]+)"',
        lambda m: f'href="{prefix}index.html?category={m.group(1)}"',
        html,
    )
    html = html.replace('href="/#rubrics"', f'href="{prefix}index.html#rubrics"')
    html = html.replace('href="/"', f'href="{prefix}index.html"')
    return html


def build_news_data():
    items = []
    for article in Article.published.select_related("category"):
        items.append({
            "title": article.title,
            "url": f"news/{article.slug}/index.html",
            "excerpt": article.excerpt,
            "body": article.body,
            "category": article.category.name,
            "categorySlug": article.category.slug,
            "date": article.published_at.strftime("%d.%m.%Y"),
            "iso": article.published_at.strftime("%Y-%m-%d"),
            "year": article.published_at.year,
            "readingTime": article.reading_time,
        })
    return items


class Command(BaseCommand):
    help = "Собирает статическую версию сайта в docs/ для публикации на GitHub Pages"

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            default=str(Path(settings.BASE_DIR) / "docs"),
            help="Папка для статической сборки (по умолчанию docs/)",
        )
        parser.add_argument(
            "--repo-url",
            default="",
            help="Ссылка на репозиторий GitHub для замены ссылки на админку",
        )

    def handle(self, *args, **options):
        output = Path(options["output"]).resolve()
        repo_url = options["repo_url"].strip()

        if output.exists():
            shutil.rmtree(output)
        output.mkdir(parents=True)

        client = Client()
        articles = list(Article.published.select_related("category"))

        # Главная страница (лента, стр. 1)
        response = client.get(reverse("news:list"))
        if response.status_code != 200:
            raise RuntimeError(f"Не удалось отрендерить главную страницу: {response.status_code}")
        index_html = rewrite_html(response.content.decode("utf-8"), depth=0, repo_url=repo_url)

        payload = json.dumps(build_news_data(), ensure_ascii=False).replace("</", "<\\/")
        injection = (
            '    <script id="news-data" type="application/json">'
            + payload
            + "</script>\n"
            '    <script src="static/js/static-news.js" defer></script>\n'
        )
        index_html = index_html.replace("</body>", injection + "</body>")
        (output / "index.html").write_text(index_html, encoding="utf-8")

        # Страницы новостей
        for article in articles:
            url = reverse("news:detail", kwargs={"slug": article.slug})
            response = client.get(url)
            if response.status_code != 200:
                raise RuntimeError(f"Не удалось отрендерить {url}: {response.status_code}")
            page_html = rewrite_html(response.content.decode("utf-8"), depth=2, repo_url=repo_url)
            page_dir = output / "news" / article.slug
            page_dir.mkdir(parents=True, exist_ok=True)
            (page_dir / "index.html").write_text(page_html, encoding="utf-8")

        # Статика
        shutil.copytree(Path(settings.BASE_DIR) / "static", output / "static")

        # Отключаем Jekyll, чтобы GitHub Pages отдавал файлы как есть
        (output / ".nojekyll").write_text("", encoding="utf-8")

        self._check_leftovers(output)
        self.stdout.write(self.style.SUCCESS(
            f"Статическая сборка готова: {output} "
            f"({len(articles)} страниц новостей + index.html)"
        ))

    @staticmethod
    def _check_leftovers(output):
        """Проверяет, что в статике не осталось корневых ссылок Django."""
        suspicious = ('href="/static/', 'src="/static/', 'href="/news/', 'href="/?', 'href="/"', 'action="/"')
        for page in output.rglob("*.html"):
            text = page.read_text(encoding="utf-8")
            for marker in suspicious:
                if marker in text:
                    raise RuntimeError(f"В {page} осталась корневая ссылка {marker}")
