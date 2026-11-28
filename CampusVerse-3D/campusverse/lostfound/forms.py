from django import forms
from django.conf import settings
from django.utils import timezone

from campus.models import Building
from campus.utils import BootstrapFormMixin

from .models import Claim, ItemReport


class ItemReportForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ItemReport
        fields = [
            "kind", "item_name", "category", "description", "date", "building", "location_detail",
            "collection_point", "contact_info", "photo",
        ]
        widgets = {
            "kind": forms.RadioSelect,
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "Colour, brand, stickers, contents…"}),
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "photo": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["kind"].widget.attrs["class"] = "btn-check"
        self.fields["collection_point"].queryset = Building.objects.all()
        self.fields["collection_point"].empty_label = "— Not applicable / keep with me —"
        self.fields["date"].initial = timezone.localdate()

    def clean_date(self):
        d = self.cleaned_data["date"]
        if d > timezone.localdate():
            raise forms.ValidationError("The date cannot be in the future.")
        if (timezone.localdate() - d).days > 365:
            raise forms.ValidationError("Reports older than a year are not accepted.")
        return d

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo and hasattr(photo, "size") and photo.size > settings.MAX_UPLOAD_BYTES:
            raise forms.ValidationError("Photos must be 5 MB or smaller.")
        return photo

    def clean_contact_info(self):
        value = self.cleaned_data["contact_info"].strip()
        if len(value) < 5:
            raise forms.ValidationError("Add a phone number or email so a match can reach you.")
        return value


class ClaimForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Claim
        fields = ["message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 3, "placeholder": "Serial number, wallpaper, contents, scratches…"})}

    def clean_message(self):
        msg = self.cleaned_data["message"].strip()
        if len(msg) < 15:
            raise forms.ValidationError("Describe the item in at least 15 characters so the finder can verify you.")
        return msg


class ItemFilterForm(BootstrapFormMixin, forms.Form):
    testid_prefix = "filter"
    q = forms.CharField(required=False, widget=forms.TextInput(attrs={"placeholder": "Item name or keyword"}))
    category = forms.ChoiceField(choices=[("", "All categories")] + list(ItemReport.Category.choices), required=False)
    building = forms.ModelChoiceField(
        queryset=Building.objects.all(), required=False, empty_label="Anywhere on campus", to_field_name="slug"
    )
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
