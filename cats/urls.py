from django.contrib.auth import views as auth
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    path("login/", auth.LoginView.as_view(redirect_authenticated_user=True), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("demo/", views.demo_login, name="demo_login"),
    path("redheads/", views.toggle_redheads, name="toggle_redheads"),
    path("portrait.svg", views.portrait_svg, name="portrait"),
    path("discover/", views.discover, name="discover"),
    path("cats/<int:pk>/swipe/", views.swipe, name="swipe"),
    path("undo/", views.undo, name="undo"),
    path("profile/", views.edit_cat, name="edit_cat"),
    path("matches/", views.matches, name="matches"),
    path("matches/<int:pk>/", views.chat, name="chat"),
    path("matches/<int:pk>/messages/", views.messages_since, name="messages_since"),
    path("matches/<int:pk>/unmatch/", views.unmatch, name="unmatch"),
]
