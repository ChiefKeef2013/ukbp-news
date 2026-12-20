from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def query_transform(context, **kwargs):
    """Сохраняет активные фильтры при переключении страниц и рубрик."""
    query = context["request"].GET.copy()
    for key, value in kwargs.items():
        if value is None or value == "":
            query.pop(key, None)
        else:
            query[key] = value
    return query.urlencode()


@register.filter
def pad2(value):
    """Двузначный номер материала: 1 -> 01."""
    try:
        return f"{int(value):02d}"
    except (TypeError, ValueError):
        return value
