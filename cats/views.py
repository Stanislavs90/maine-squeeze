from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import OuterRef, Q, Subquery
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from . import demo
from .art import portrait
from .forms import CatForm, SignupForm
from .models import REDHEAD_COATS, Cat, Match, Message, Swipe

DECK_SIZE = 10


def cat_required(view):
    """Logged in, and has made a cat profile. Passes the cat as the second argument."""

    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        me = Cat.objects.filter(owner=request.user).first()
        if me is None:
            return redirect("edit_cat")
        return view(request, me, *args, **kwargs)

    return wrapper


def wants_json(request):
    return "application/json" in request.headers.get("Accept", "")


# Getting in

def home(request):
    if request.user.is_authenticated:
        return redirect("discover")
    coats = (
        ["red_tabby", "red_white", "cream"]
        if request.session.get("redheads_only")
        else ["silver_tabby", "red_tabby", "tuxedo"]
    )
    looks = [("green", "none"), ("gold", "bandana"), ("copper", "bowtie")]
    trio = [portrait(c, e, o, uid=f"h{i}") for i, (c, (e, o)) in enumerate(zip(coats, looks))]
    return render(request, "cats/home.html", {"trio": trio, "allow_demo": settings.DEBUG})


def signup(request):
    if request.user.is_authenticated:
        return redirect("discover")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("edit_cat")
    return render(request, "registration/signup.html", {"form": form})


@require_POST
def demo_login(request):
    """One-click look around as a ready-made cat. Local development only."""
    if not settings.DEBUG:
        raise Http404
    demo.seed()
    user, created = get_user_model().objects.get_or_create(username="demo")
    if created:
        user.set_unusable_password()
        user.save()
    Cat.objects.get_or_create(owner=user, defaults={
        "name": "Biscuit", "sex": "m", "age": 3, "weight": 18, "town": "Augusta, ME",
        "coat": "red_tabby", "eyes": "green", "outfit": "bowtie", "goal": "love",
        "bio": "Kneads everyone equally.",
    })
    red = request.session.get("redheads_only", False)
    login(request, user)
    request.session["redheads_only"] = red
    return redirect("discover")


@require_POST
def toggle_redheads(request):
    request.session["redheads_only"] = not request.session.get("redheads_only", False)
    back = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}):
        back = reverse("home")
    return redirect(back)


@require_GET
def portrait_svg(request):
    svg = portrait(
        request.GET.get("coat"), request.GET.get("eyes"), request.GET.get("outfit"), uid="preview"
    )
    return HttpResponse(svg, content_type="image/svg+xml")


@login_required
def edit_cat(request):
    cat = Cat.objects.filter(owner=request.user).first()
    form = CatForm(request.POST or None, request.FILES or None, instance=cat)
    if request.method == "POST" and form.is_valid():
        saved = form.save(commit=False)
        saved.owner = request.user
        saved.save()
        messages.success(request, "Profile saved.")
        return redirect("discover" if cat is None else "edit_cat")
    preview = portrait(
        form["coat"].value(), form["eyes"].value(), form["outfit"].value(), uid="preview"
    )
    return render(request, "cats/edit_cat.html", {
        "form": form, "is_new": cat is None or cat.pk is None, "preview": preview,
    })


# Swiping

@cat_required
def discover(request, me):
    sex = request.GET.get("sex", "")
    goal = request.GET.get("goal", "")
    pool = Cat.objects.exclude(pk=me.pk).exclude(
        pk__in=Swipe.objects.filter(swiper=me).values("target")
    )
    if request.session.get("redheads_only"):
        pool = pool.filter(coat__in=REDHEAD_COATS)
    if sex in Cat.Sex.values:
        pool = pool.filter(sex=sex)
    if goal in Cat.Goal.values:
        pool = pool.filter(goal=goal)
    return render(request, "cats/discover.html", {
        "deck": pool.order_by("pk")[:DECK_SIZE],
        "sex": sex, "goal": goal,
        "sexes": Cat.Sex.choices, "goals": Cat.Goal.choices,
        "can_undo": Swipe.objects.filter(swiper=me).exists(),
    })


@cat_required
@require_POST
def swipe(request, me, pk):
    target = get_object_or_404(Cat.objects.exclude(pk=me.pk), pk=pk)
    liked = request.POST.get("liked") == "1"
    match = None
    with transaction.atomic():
        mine, created = Swipe.objects.get_or_create(
            swiper=me, target=target, defaults={"liked": liked}
        )
        if created and liked:
            if target.is_demo:
                demo.respond_to_like(target, me)
            if Swipe.objects.filter(swiper=target, target=me, liked=True).exists():
                match = Match.between(me, target)
                if target.is_demo:
                    demo.say_hello(match, target)
    if wants_json(request):
        return JsonResponse({
            "match": match and {"name": target.name, "url": reverse("chat", args=[match.pk])}
        })
    if match:
        messages.success(request, f"You and {target.name} like each other.")
        return redirect("chat", pk=match.pk)
    return redirect("discover")


@cat_required
@require_POST
def undo(request, me):
    last = Swipe.objects.filter(swiper=me).order_by("-pk").first()
    if last is None:
        messages.info(request, "Nothing to undo yet.")
    elif me.matches.filter(Q(cat_a=last.target) | Q(cat_b=last.target)).exists():
        messages.info(request, f"You already matched with {last.target}. Unmatch from the chat instead.")
    else:
        last.delete()
        messages.success(request, f"{last.target} is back in your deck.")
    return redirect("discover")


# Matches and chat

@cat_required
def matches(request, me):
    newest = Message.objects.filter(match=OuterRef("pk")).order_by("-pk")
    rows = (
        me.matches.select_related("cat_a", "cat_b")
        .annotate(last_body=Subquery(newest.values("body")[:1]),
                  last_id=Subquery(newest.values("pk")[:1]))
        .order_by("-last_id", "-pk")
    )
    unread = set(Message.objects.filter(match__in=me.matches, read=False)
                 .exclude(sender=me).values_list("match_id", flat=True))
    items = [{"match": m, "cat": m.other(me), "unread": m.pk in unread} for m in rows]
    return render(request, "cats/matches.html", {"items": items})


def get_match(me, pk):
    return get_object_or_404(me.matches.select_related("cat_a", "cat_b"), pk=pk)


def as_json(message, me):
    return {"id": message.pk, "mine": message.sender_id == me.pk, "body": message.body}


@cat_required
def chat(request, me, pk):
    match = get_match(me, pk)
    other = match.other(me)
    if request.method == "POST":
        body = request.POST.get("body", "").strip()[:500]
        if body:
            Message.objects.create(match=match, sender=me, body=body)
            if other.is_demo:
                demo.reply(match, other)
        if wants_json(request):
            return JsonResponse({"ok": bool(body)})
        return redirect("chat", pk=pk)
    match.messages.filter(read=False).exclude(sender=me).update(read=True)
    return render(request, "cats/chat.html", {
        "match": match, "other": other, "thread": match.messages.all(),
    })


@cat_required
@require_GET
def messages_since(request, me, pk):
    match = get_match(me, pk)
    try:
        after = int(request.GET.get("after", 0))
    except ValueError:
        after = 0
    fresh = list(match.messages.filter(pk__gt=after))
    match.messages.filter(pk__in=[m.pk for m in fresh]).exclude(sender=me).update(read=True)
    return JsonResponse({"messages": [as_json(m, me) for m in fresh]})


@cat_required
@require_POST
def unmatch(request, me, pk):
    match = get_match(me, pk)
    other = match.other(me)
    with transaction.atomic():
        match.delete()
        # Turn the like into a pass so the two don't meet again.
        Swipe.objects.filter(swiper=me, target=other).update(liked=False)
    messages.info(request, f"You and {other.name} are no longer matched.")
    return redirect("matches")
