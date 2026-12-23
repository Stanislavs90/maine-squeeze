from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from .art import portrait


class Coat(models.TextChoices):
    RED_TABBY = "red_tabby", "Red tabby"
    RED_SOLID = "red_solid", "Solid red"
    RED_WHITE = "red_white", "Red and white"
    CREAM = "cream", "Strawberry blond"
    BROWN_TABBY = "brown_tabby", "Brown tabby"
    SILVER_TABBY = "silver_tabby", "Silver tabby"
    BLACK = "black", "Black smoke"
    BLUE = "blue", "Blue"
    TORTIE = "tortie", "Tortoiseshell"
    TUXEDO = "tuxedo", "Black and white"
    WHITE = "white", "White"


# Everything the Redheads-only switch lets through.
REDHEAD_COATS = [Coat.RED_TABBY, Coat.RED_SOLID, Coat.RED_WHITE, Coat.CREAM]


class Cat(models.Model):
    class Sex(models.TextChoices):
        FEMALE = "f", "Girl"
        MALE = "m", "Boy"

    class Eyes(models.TextChoices):
        GREEN = "green", "Green"
        GOLD = "gold", "Gold"
        COPPER = "copper", "Copper"
        BLUE = "blue", "Blue"

    class Outfit(models.TextChoices):
        NONE = "none", "Just fur"
        BOWTIE = "bowtie", "Bow tie"
        BANDANA = "bandana", "Bandana"
        BELL = "bell", "Collar and bell"

    class Goal(models.TextChoices):
        LOVE = "love", "One true lap-mate"
        NAPS = "naps", "Someone to nap on"
        ZOOMIES = "zoomies", "A 3 a.m. zoomies partner"
        BIRDS = "birds", "Company at the window"

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="cat", null=True, blank=True,
    )
    name = models.CharField(max_length=30)
    sex = models.CharField(max_length=1, choices=Sex.choices)
    age = models.PositiveSmallIntegerField("age in years", validators=[MaxValueValidator(25)])
    weight = models.PositiveSmallIntegerField(
        "weight in pounds", validators=[MinValueValidator(2), MaxValueValidator(40)]
    )
    town = models.CharField(max_length=60)
    coat = models.CharField(max_length=20, choices=Coat.choices, default=Coat.RED_TABBY)
    eyes = models.CharField(max_length=10, choices=Eyes.choices, default=Eyes.GREEN)
    outfit = models.CharField(max_length=10, choices=Outfit.choices, default=Outfit.NONE)
    goal = models.CharField("looking for", max_length=10, choices=Goal.choices, default=Goal.LOVE)
    bio = models.TextField(max_length=300, blank=True)
    photo = models.ImageField(upload_to="cats/", blank=True)
    is_demo = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    @property
    def is_redhead(self):
        return self.coat in REDHEAD_COATS

    @property
    def age_label(self):
        return "Kitten" if self.age == 0 else f"{self.age} yr" + ("s" if self.age != 1 else "")

    @property
    def portrait(self):
        return portrait(self.coat, self.eyes, self.outfit, uid=f"c{self.pk or 0}")

    @property
    def matches(self):
        return Match.objects.filter(Q(cat_a=self) | Q(cat_b=self))


class Swipe(models.Model):
    swiper = models.ForeignKey(Cat, on_delete=models.CASCADE, related_name="swipes_made")
    target = models.ForeignKey(Cat, on_delete=models.CASCADE, related_name="swipes_received")
    liked = models.BooleanField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["swiper", "target"], name="one_swipe_per_pair"),
            models.CheckConstraint(condition=~Q(swiper=models.F("target")), name="no_self_swipe"),
        ]

    def __str__(self):
        return f"{self.swiper} {'liked' if self.liked else 'passed on'} {self.target}"


class Match(models.Model):
    """cat_a always has the lower id, so each pair can only match once."""

    cat_a = models.ForeignKey(Cat, on_delete=models.CASCADE, related_name="+")
    cat_b = models.ForeignKey(Cat, on_delete=models.CASCADE, related_name="+")
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "matches"
        constraints = [
            models.UniqueConstraint(fields=["cat_a", "cat_b"], name="one_match_per_pair"),
            models.CheckConstraint(condition=Q(cat_a__lt=models.F("cat_b")), name="match_ordered"),
        ]

    def __str__(self):
        return f"{self.cat_a} + {self.cat_b}"

    @classmethod
    def between(cls, one, two):
        a, b = sorted((one, two), key=lambda c: c.pk)
        return cls.objects.get_or_create(cat_a=a, cat_b=b)[0]

    def other(self, cat):
        return self.cat_b if self.cat_a_id == cat.pk else self.cat_a


class Message(models.Model):
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(Cat, on_delete=models.CASCADE, related_name="+")
    body = models.CharField(max_length=500)
    read = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pk"]

    def __str__(self):
        return f"{self.sender}: {self.body[:40]}"
