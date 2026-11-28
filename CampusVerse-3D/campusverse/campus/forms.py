from django.utils.text import slugify
from django import forms

from .models import Building, Classroom
from .utils import BootstrapFormMixin


class BuildingForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Building
        fields = [
            "name", "code", "kind", "description", "open_hours", "floors", "is_lost_found_desk",
            "map_x", "map_y", "width", "depth", "height", "color",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "color": forms.TextInput(attrs={"type": "color"}),
        }

    def clean_code(self):
        return self.cleaned_data["code"].upper()

    def clean(self):
        data = super().clean()
        x, w = data.get("map_x"), data.get("width")
        y, d = data.get("map_y"), data.get("depth")
        if x is not None and w and x + w > 560:
            self.add_error("width", "Building would extend past the right edge of the map (x + width ≤ 560).")
        if y is not None and d and y + d > 560:
            self.add_error("depth", "Building would extend past the bottom edge of the map (y + depth ≤ 560).")
        return data

    def save(self, commit=True):
        obj = super().save(commit=False)
        if not obj.slug:
            base = slugify(obj.name) or obj.code.lower()
            slug, n = base, 2
            while Building.objects.filter(slug=slug).exclude(pk=obj.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            obj.slug = slug
        if commit:
            obj.save()
        return obj


class ClassroomForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Classroom
        fields = ["building", "name", "floor", "capacity", "room_type", "has_projector"]

    def clean(self):
        data = super().clean()
        b, name = data.get("building"), data.get("name")
        if b and name and Classroom.objects.filter(building=b, name__iexact=name).exclude(pk=self.instance.pk).exists():
            self.add_error("name", f"{b.name} already has a room called {name}.")
        return data
