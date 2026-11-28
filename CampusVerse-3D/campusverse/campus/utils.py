from django import forms
from django.core.paginator import Paginator


class BootstrapFormMixin:
    """Adds Bootstrap 5 classes and stable data-testid attributes to every widget."""

    testid_prefix = "field"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxSelectMultiple):
                css = ""
            elif isinstance(widget, forms.CheckboxInput):
                css = "form-check-input"
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                css = "form-select"
            else:
                css = "form-control"
            if css:
                widget.attrs["class"] = f"{widget.attrs.get('class', '')} {css}".strip()
            widget.attrs.setdefault("data-testid", f"{self.testid_prefix}-{name.replace('_', '-')}")


def paginate(request, queryset, per_page=9):
    """Return (page_obj, querystring-without-page) for templates/includes/pagination.html."""
    page = Paginator(queryset, per_page).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return page, params.urlencode()
