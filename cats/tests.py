import io
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from . import demo
from .art import COATS, portrait
from .models import REDHEAD_COATS, Cat, Coat, Match, Message, Swipe

User = get_user_model()
JSON = {"headers": {"accept": "application/json"}}


def make_cat(name, coat="brown_tabby", **extra):
    owner = User.objects.create_user(name.lower(), password="tufts-and-ruffs")
    values = {"sex": "f", "age": 3, "weight": 14, "town": "Bath, ME", **extra}
    return Cat.objects.create(owner=owner, name=name, coat=coat, **values)


class AppTests(TestCase):
    def setUp(self):
        self.ana = make_cat("Ana", "red_tabby")
        self.bo = make_cat("Bo")
        self.cy = make_cat("Cy", "red_white")
        self.client.force_login(self.ana.owner)

    def like(self, swiper, target, liked="1", **extra):
        self.client.force_login(swiper.owner)
        return self.client.post(reverse("swipe", args=[target.pk]), {"liked": liked}, **extra)

    def deck(self, **query):
        return [c.name for c in self.client.get(reverse("discover"), query).context["deck"]]

    def test_match_needs_both_sides(self):
        self.assertIsNone(self.like(self.ana, self.bo, **JSON).json()["match"])
        self.assertEqual(self.like(self.bo, self.ana, **JSON).json()["match"]["name"], "Ana")
        self.assertEqual(Match.objects.count(), 1)

    def test_pass_never_matches(self):
        self.like(self.ana, self.bo, liked="0")
        self.like(self.bo, self.ana)
        self.assertFalse(Match.objects.exists())

    def test_cannot_swipe_self_and_repeat_swipe_is_ignored(self):
        self.assertEqual(self.like(self.ana, self.ana).status_code, 404)
        self.like(self.ana, self.bo, liked="0")
        self.like(self.ana, self.bo)
        self.assertFalse(Swipe.objects.get(swiper=self.ana).liked)

    def test_deck_hides_self_and_swiped(self):
        self.assertEqual(self.deck(), ["Bo", "Cy"])
        self.like(self.ana, self.bo, liked="0")
        self.assertEqual(self.deck(), ["Cy"])

    def test_redheads_only(self):
        response = self.client.post(reverse("toggle_redheads"), {"next": "/discover/"}, follow=True)
        self.assertContains(response, '<body class="red">')
        self.assertEqual(self.deck(), ["Cy"])
        self.client.post(reverse("toggle_redheads"))
        self.assertEqual(self.deck(), ["Bo", "Cy"])

    def test_toggle_does_not_redirect_off_site(self):
        response = self.client.post(reverse("toggle_redheads"), {"next": "https://evil.example/"})
        self.assertRedirects(response, "/", fetch_redirect_response=False)

    def test_filters(self):
        make_cat("Dot", sex="m", goal="naps")
        self.assertEqual(self.deck(sex="m"), ["Dot"])
        self.assertEqual(self.deck(goal="naps"), ["Dot"])
        self.assertEqual(self.deck(sex="nonsense"), ["Bo", "Cy", "Dot"])

    def test_undo(self):
        self.like(self.ana, self.bo, liked="0")
        self.client.post(reverse("undo"))
        self.assertIn("Bo", self.deck())

    def test_chat_is_private_and_escaped(self):
        match = Match.between(self.ana, self.bo)
        url = reverse("chat", args=[match.pk])
        self.client.post(url, {"body": "<script>meow</script>"})
        self.assertNotContains(self.client.get(url), "<script>meow")
        self.client.force_login(self.bo.owner)
        fresh = self.client.get(reverse("messages_since", args=[match.pk])).json()["messages"]
        self.assertEqual((len(fresh), fresh[0]["mine"]), (1, False))
        self.assertTrue(Message.objects.get().read)
        self.client.force_login(self.cy.owner)
        for name in ("chat", "messages_since"):
            self.assertEqual(self.client.get(reverse(name, args=[match.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("unmatch", args=[match.pk])).status_code, 404)

    def test_unmatch_keeps_them_apart(self):
        self.like(self.bo, self.ana)
        self.like(self.ana, self.bo)
        self.client.post(reverse("unmatch", args=[Match.objects.get().pk]))
        self.assertFalse(Match.objects.exists())
        self.assertNotIn("Bo", self.deck())

    def test_demo_cats(self):
        self.assertEqual((demo.seed(), demo.seed()), (len(demo.CATS), 0))
        for cat in Cat.objects.filter(is_demo=True):
            self.like(self.ana, cat)
        self.assertGreater(self.ana.matches.count(), 0)
        self.assertLess(self.ana.matches.count(), len(demo.CATS))
        match = self.ana.matches.first()
        self.client.post(reverse("chat", args=[match.pk]), {"body": "hi"})
        self.assertEqual(match.messages.count(), 3)  # hello, hi, reply
        self.assertEqual(self.client.get(reverse("matches")).status_code, 200)

    def test_demo_login_is_development_only(self):
        self.client.logout()
        self.assertEqual(self.client.post(reverse("demo_login")).status_code, 404)
        with override_settings(DEBUG=True):
            self.assertRedirects(self.client.post(reverse("demo_login")), reverse("discover"))

    def test_every_page_needs_login(self):
        self.client.logout()
        for name in ("discover", "matches", "edit_cat"):
            self.assertIn("/login/", self.client.get(reverse(name)).url)


class ProfileTests(TestCase):
    data = {"name": "Rye", "sex": "m", "age": 2, "weight": 17, "town": "Orono, ME", "coat": "cream",
            "eyes": "blue", "outfit": "bell", "goal": "naps", "bio": "Loaf."}

    def test_signup_then_profile(self):
        response = self.client.post(reverse("signup"), {
            "username": "human", "password1": "long-tail-9", "password2": "long-tail-9"})
        self.assertRedirects(response, reverse("edit_cat"))
        self.assertRedirects(self.client.get(reverse("discover")), reverse("edit_cat"))
        self.assertRedirects(self.client.post(reverse("edit_cat"), self.data), reverse("discover"))
        self.assertTrue(Cat.objects.get().is_redhead)

    def test_photo_rules(self):
        self.client.force_login(User.objects.create_user("human"))

        def upload(name, content):
            photo = SimpleUploadedFile(name, content)
            return self.client.post(reverse("edit_cat"), {**self.data, "photo": photo})

        def picture(fmt):
            out = io.BytesIO()
            Image.new("RGB", (8, 8), "orange").save(out, fmt)
            return out.getvalue()

        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            self.assertEqual(upload("x.png", b"<svg onload=alert(1)>").status_code, 200)
            self.assertEqual(upload("x.gif", picture("GIF")).status_code, 200)
            self.assertFalse(Cat.objects.exists())
            self.assertEqual(upload("x.png", picture("PNG")).status_code, 302)
            self.assertTrue(Cat.objects.get().photo)
            self.assertEqual(self.client.get(reverse("edit_cat")).status_code, 200)

    def test_portraits(self):
        self.assertEqual(set(COATS), set(Coat.values))
        self.assertTrue(set(REDHEAD_COATS) <= set(COATS))
        self.assertNotIn("<script", portrait("<script>", "<script>", "<script>"))
        self.assertEqual(self.client.get(reverse("portrait"), {"coat": "tortie"}).status_code, 200)
