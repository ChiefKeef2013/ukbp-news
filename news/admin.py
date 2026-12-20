from django.contrib import admin

from .models import Article, Category

admin.site.site_header = "УКБП · Управление новостями"
admin.site.site_title = "Новости УКБП"
admin.site.index_title = "Панель администратора"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "published_at", "is_published")
    list_display_links = ("title",)
    list_editable = ("is_published",)
    list_filter = ("is_published", "category", "published_at")
    search_fields = ("title", "excerpt", "body")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "published_at"
    autocomplete_fields = ("category",)
    fieldsets = (
        ("Содержание", {
            "fields": ("title", "slug", "category", "excerpt", "body"),
        }),
        ("Публикация", {
            "fields": ("published_at", "is_published"),
        }),
    )
