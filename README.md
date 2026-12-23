# Maine Squeeze

A dating app for Maine Coons, built with Django. Flip **Redheads only** in the header and the app
turns ginger and shows only red tabby, solid red, red and white, and strawberry blond cats.

## Run it

You need Python 3.10 or newer.

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_cats
python manage.py runserver
```

Open http://127.0.0.1:8000 and choose **Look around as Biscuit**, or sign up your own cat.

- Tests: `python manage.py test`
- Admin: `python manage.py createsuperuser`, then open `/admin/`

## Where things are

| File | What it does |
| --- | --- |
| `cats/models.py` | Cat, Swipe, Match, Message, and which coats count as redheads |
| `cats/views.py` | Every page and action |
| `cats/art.py` | Draws the cat portraits as SVG |
| `cats/demo.py` | Demo cats, whether they like you back, and their canned replies |
| `cats/static/cats/style.css` | Styles. The ginger theme is the `body.red` block |

## Put it online

`render.yaml` describes the hosting setup for Render: connect the GitHub repo as a Blueprint.
Production settings come from environment variables:

| Variable | Purpose |
| --- | --- |
| `DJANGO_DEBUG` | `0` in production. Also turns off the Biscuit login |
| `DJANGO_SECRET_KEY` | Required in production |
| `DJANGO_ALLOWED_HOSTS` | Your domains, comma separated |
| `DATA_DIR` | Folder for the database and photos. Use a persistent disk |

Before inviting many people, add email, password reset, login rate limiting and photo moderation.
