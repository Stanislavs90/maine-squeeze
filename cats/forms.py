from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Cat

MAX_PHOTO_BYTES = 5 * 1024 * 1024
PHOTO_FORMATS = {"JPEG", "PNG", "WEBP"}


class SignupForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ("username",)


class CatForm(forms.ModelForm):
    class Meta:
        model = Cat
        fields = [
            "name", "sex", "age", "weight", "town",
            "coat", "eyes", "outfit", "photo", "goal", "bio",
        ]
        widgets = {
            "coat": forms.RadioSelect,
            "eyes": forms.RadioSelect,
            "outfit": forms.RadioSelect,
            "sex": forms.RadioSelect,
            "bio": forms.Textarea(attrs={"rows": 4, "maxlength": 300}),
            "town": forms.TextInput(attrs={"placeholder": "Bar Harbor, ME"}),
            "photo": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        }
        help_texts = {
            "age": "Use 0 for a kitten.",
            "photo": "Optional. JPEG, PNG or WebP, up to 5 MB. Replaces the drawn portrait.",
            "bio": "Up to 300 characters.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Django adds an empty radio for choices without a default.
        self.fields["sex"].choices = Cat.Sex.choices

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        image = getattr(photo, "image", None)  # only set on a fresh upload
        if image is not None:
            if photo.size > MAX_PHOTO_BYTES:
                raise forms.ValidationError("That photo is over 5 MB. Choose a smaller one.")
            if image.format not in PHOTO_FORMATS:
                raise forms.ValidationError("Use a JPEG, PNG or WebP photo.")
        return photo
