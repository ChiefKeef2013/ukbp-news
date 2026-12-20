from django.urls import path

from .views import ArticleDetailView, ArticleListView

app_name = "news"

urlpatterns = [
    path("", ArticleListView.as_view(), name="list"),
    path("news/<str:slug>/", ArticleDetailView.as_view(), name="detail"),
]
