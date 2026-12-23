from django.contrib import admin

from .models import Cat, Match, Message, Swipe


@admin.register(Cat)
class CatAdmin(admin.ModelAdmin):
    list_display = ("name", "coat", "sex", "age", "town", "owner", "is_demo")
    list_filter = ("coat", "sex", "goal", "is_demo")
    search_fields = ("name", "town", "owner__username")


@admin.register(Swipe)
class SwipeAdmin(admin.ModelAdmin):
    list_display = ("swiper", "target", "liked", "created")
    list_filter = ("liked",)


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ("__str__", "created")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("sender", "match", "body", "read", "created")
