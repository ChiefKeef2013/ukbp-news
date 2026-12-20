from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Article, Category


class ArticleFactoryMixin:
    @staticmethod
    def make_article(category, title, days_ago=1, **kwargs):
        return Article.objects.create(
            category=category,
            title=title,
            slug=kwargs.pop("slug", title.lower().replace(" ", "-")),
            excerpt=kwargs.pop("excerpt", f"Описание: {title}"),
            body=kwargs.pop("body", f"Текст материала: {title}"),
            published_at=kwargs.pop(
                "published_at", timezone.now() - timedelta(days=days_ago)
            ),
            **kwargs,
        )


class NewsViewTests(ArticleFactoryMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.achievements = Category.objects.create(
            name="Достижения", slug="achievements", icon="trophy"
        )
        cls.employees = Category.objects.create(
            name="Сотрудникам", slug="employees", icon="users"
        )
        cls.first = cls.make_article(
            cls.achievements, "От рабочего места в Кремль", days_ago=1
        )
        cls.second = cls.make_article(
            cls.employees, "Специальное предложение", days_ago=2
        )
        cls.draft = cls.make_article(
            cls.achievements, "Черновик", days_ago=0, is_published=False
        )

    def test_main_page_shows_only_published_articles(self):
        response = self.client.get(reverse("news:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.first.title)
        self.assertContains(response, self.second.title)
        self.assertNotContains(response, self.draft.title)
        self.assertEqual(response.context["total_articles"], 2)

    def test_full_text_search(self):
        response = self.client.get(reverse("news:list"), {"q": "Кремль"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 1)
        self.assertContains(response, self.first.title)
        self.assertNotContains(response, self.second.title)

    def test_search_without_results_shows_empty_state(self):
        response = self.client.get(reverse("news:list"), {"q": "неттакойновости"})
        self.assertContains(response, "Новости не найдены")
        self.assertEqual(response.context["result_count"], 0)

    def test_category_filter(self):
        response = self.client.get(
            reverse("news:list"), {"category": self.employees.slug}
        )
        self.assertEqual(response.context["result_count"], 1)
        self.assertContains(response, self.second.title)
        self.assertNotContains(response, self.first.title)

    def test_year_filter(self):
        response = self.client.get(
            reverse("news:list"), {"year": self.first.published_at.year}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 2)

    def test_published_article_detail(self):
        response = self.client.get(self.first.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.first.title)
        self.assertContains(response, "Скопировать ссылку")

    def test_draft_article_returns_404(self):
        response = self.client.get(self.draft.get_absolute_url())
        self.assertEqual(response.status_code, 404)

    def test_future_article_is_not_visible(self):
        future = self.make_article(
            self.achievements,
            "Будущая новость",
            published_at=timezone.now() + timedelta(days=2),
        )
        response = self.client.get(reverse("news:list"))
        self.assertNotContains(response, future.title)
        self.assertEqual(self.client.get(future.get_absolute_url()).status_code, 404)

    def test_unknown_category_is_ignored(self):
        response = self.client.get(reverse("news:list"), {"category": "unknown"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 2)
        self.assertIsNone(response.context["active_category"])

    def test_article_number_matches_feed_order(self):
        newest = self.client.get(self.first.get_absolute_url())
        older = self.client.get(self.second.get_absolute_url())
        self.assertEqual(newest.context["article_number"], 1)
        self.assertEqual(older.context["article_number"], 2)

    def test_feed_summary_reading_time(self):
        response = self.client.get(reverse("news:list"))
        self.assertGreaterEqual(response.context["total_reading_time"], 2)


class PaginationTests(ArticleFactoryMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Новости", slug="news")
        for index in range(7):
            cls.make_article(
                category, f"Новость {index}", days_ago=index + 1
            )

    def test_first_and_second_pages(self):
        url = reverse("news:list")
        first_page = self.client.get(url)
        second_page = self.client.get(url, {"page": 2})
        self.assertEqual(len(first_page.context["articles"]), 6)
        self.assertEqual(len(second_page.context["articles"]), 1)
        self.assertContains(first_page, "pagination")

    def test_nonexistent_page_returns_404(self):
        response = self.client.get(reverse("news:list"), {"page": 99})
        self.assertEqual(response.status_code, 404)


class SeedCommandTests(TestCase):
    def test_seed_is_repeatable(self):
        call_command("seed_news", verbosity=0)
        self.assertEqual(Category.objects.count(), 5)
        self.assertEqual(Article.objects.count(), 28)
        call_command("seed_news", verbosity=0)
        self.assertEqual(Category.objects.count(), 5)
        self.assertEqual(Article.objects.count(), 28)
