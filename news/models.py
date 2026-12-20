import math

from django.db import models
from django.urls import reverse
from django.utils import timezone


class PublishedArticleManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(
            is_published=True,
            published_at__lte=timezone.now(),
        )


class Category(models.Model):
    ICON_CHOICES = [
        ("trophy", "Достижение"),
        ("users", "Сотрудники"),
        ("heart", "Спорт и досуг"),
        ("sparkles", "Событие"),
        ("factory", "Производство"),
    ]

    name = models.CharField("Название", max_length=100, unique=True)
    slug = models.SlugField("Слаг", max_length=100, unique=True)
    description = models.CharField("Описание", max_length=255, blank=True)
    icon = models.CharField(
        "Иконка", max_length=32, choices=ICON_CHOICES, default="sparkles"
    )

    class Meta:
        ordering = ("name",)
        verbose_name = "Рубрика"
        verbose_name_plural = "Рубрики"

    def __str__(self):
        return self.name


class Article(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="articles",
        verbose_name="Рубрика",
    )
    title = models.CharField("Заголовок", max_length=200)
    slug = models.SlugField(
        "Слаг", max_length=180, unique=True, allow_unicode=True
    )
    excerpt = models.TextField("Краткое описание", max_length=400)
    body = models.TextField("Текст новости")
    published_at = models.DateTimeField("Дата публикации", db_index=True)
    is_published = models.BooleanField("Опубликовано", default=True)
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    objects = models.Manager()
    published = PublishedArticleManager()

    class Meta:
        ordering = ("-published_at", "-id")
        verbose_name = "Новость"
        verbose_name_plural = "Новости"
        indexes = [
            models.Index(fields=("-published_at", "is_published")),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("news:detail", kwargs={"slug": self.slug})

    @property
    def reading_time(self):
        words = len(self.body.split())
        return max(1, math.ceil(words / 180))
