import math

from django.db.models import Count, Q
from django.utils import timezone
from django.views.generic import DetailView, ListView

from .models import Article, Category


def estimate_reading_time(text):
    """Оценка времени чтения в минутах (как в Article.reading_time)."""
    return max(1, math.ceil(len(text.split()) / 180))


class ArticleListView(ListView):
    template_name = "news/article_list.html"
    context_object_name = "articles"
    paginate_by = 6

    def get_queryset(self):
        queryset = Article.published.select_related("category")

        self.query = self.request.GET.get("q", "").strip()
        requested_category = self.request.GET.get("category", "").strip()
        self.active_category = (
            Category.objects.filter(slug=requested_category).first()
            if requested_category
            else None
        )
        self.category_slug = self.active_category.slug if self.active_category else ""
        year = self.request.GET.get("year", "").strip()
        self.year = int(year) if year.isdigit() else None

        if self.query:
            queryset = queryset.filter(
                Q(title__icontains=self.query)
                | Q(excerpt__icontains=self.query)
                | Q(body__icontains=self.query)
                | Q(category__name__icontains=self.query)
            )
        if self.category_slug:
            queryset = queryset.filter(category__slug=self.category_slug)
        if self.year:
            queryset = queryset.filter(published_at__year=self.year)

        return queryset

    def get_context_data(self, **kwargs):
        result_count = self.object_list.count()
        context = super().get_context_data(**kwargs)
        now = timezone.now()
        published_filter = Q(
            articles__is_published=True,
            articles__published_at__lte=now,
        )
        published_articles = Article.published.select_related("category")

        context.update({
            "categories": Category.objects.annotate(
                article_count=Count("articles", filter=published_filter)
            ).filter(article_count__gt=0),
            "available_years": list(
                published_articles.dates("published_at", "year", order="DESC")
            ),
            "query": self.query,
            "category_slug": self.category_slug,
            "selected_year": self.year,
            "active_category": self.active_category,
            "result_count": result_count,
            "is_filtered": bool(self.query or self.category_slug or self.year),
            "total_articles": published_articles.count(),
            "total_reading_time": sum(
                estimate_reading_time(body)
                for body in Article.published.values_list("body", flat=True)
            ),
            "latest_article": published_articles.first(),
        })
        return context


class ArticleDetailView(DetailView):
    template_name = "news/article_detail.html"
    context_object_name = "article"

    def get_queryset(self):
        return Article.published.select_related("category")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        article = self.object
        published = Article.published.select_related("category")

        newer_count = published.filter(
            Q(published_at__gt=article.published_at)
            | Q(published_at=article.published_at, pk__gt=article.pk)
        ).count()

        context.update({
            "related_articles": published.filter(
                category=article.category
            ).exclude(pk=article.pk)[:3],
            "previous_article": published.filter(
                published_at__lt=article.published_at
            ).first(),
            "next_article": published.filter(
                published_at__gt=article.published_at
            ).last(),
            "article_number": newer_count + 1,
            "total_articles": published.count(),
        })
        return context
