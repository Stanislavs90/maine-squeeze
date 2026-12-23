"""Demo cats: who they are, whether they like you back, and what they say."""
from .models import Cat, Match, Message, Swipe

# name, sex, age, weight, town, coat, eyes, outfit, goal, bio
CATS = [
    ("Rusty", "m", 4, 19, "Camden, ME", "red_tabby", "green", "bandana", "love",
     "Retired barn supervisor. I say hello with my whole face and I have never closed a cabinet I opened."),
    ("Ginger Snap", "f", 3, 13, "Portland, ME", "red_white", "gold", "none", "zoomies",
     "One in five orange cats is a girl, and I bring it up at dinner. I chirp at birds, plumbers and the moon."),
    ("Chowder", "m", 6, 21, "Rockland, ME", "cream", "blue", "bowtie", "naps",
     "Built like a couch, and I prefer to be used as one. Will share the sunny spot after noon."),
    ("Maple", "f", 2, 12, "Bethel, ME", "red_solid", "copper", "bell", "birds",
     "Leaf-colored, so nobody finds me in October. Seeking a quiet gentleman with his own windowsill."),
    ("Captain Marmalade", "m", 8, 23, "Boothbay Harbor, ME", "red_tabby", "gold", "bell", "love",
     "Twelve seasons on a lobster boat. No teeth marks on anything I didn't mean to bite."),
    ("Paprika", "f", 1, 10, "Bangor, ME", "red_tabby", "copper", "none", "zoomies",
     "I learned to open the fridge this year. Looking for someone tall enough to reach the top shelf."),
    ("Moose", "m", 5, 24, "Millinocket, ME", "brown_tabby", "gold", "none", "naps",
     "Yes, that is my real weight. No, I will not get off the keyboard."),
    ("Juniper", "f", 4, 14, "Stonington, ME", "silver_tabby", "green", "none", "birds",
     "I have a favorite chickadee and he has a favorite window. Slow blinks only on the first date."),
    ("Bartholomew", "m", 7, 20, "Kennebunkport, ME", "tuxedo", "gold", "bowtie", "love",
     "Always dressed for the occasion. The occasion is breakfast, at 4:45."),
    ("Fog", "m", 3, 17, "Lubec, ME", "blue", "copper", "none", "naps",
     "I roll in, I sit on things, I leave when I'm ready."),
    ("Clementine", "f", 5, 13, "Belfast, ME", "tortie", "green", "bandana", "zoomies",
     "Half redhead, all opinions. I drink from the tap and you will turn it on."),
    ("Midnight", "f", 2, 12, "Freeport, ME", "black", "gold", "bell", "birds",
     "You will step on me in the hallway. We'll laugh about it later."),
    ("Nor'easter", "m", 6, 22, "Eastport, ME", "white", "blue", "none", "zoomies",
     "Arrives overnight, knocks out the power, sheds eight inches."),
    ("Blueberry", "f", 1, 11, "Machias, ME", "blue", "gold", "bowtie", "love",
     "Small, sweet, and I stain the good sofa."),
]

REPLIES = [
    "Mrrrp. That's a yes in Maine Coon.",
    "I read your message, then sat on it. That's how I show interest.",
    "Tell me about your windowsill. Which way does it face?",
    "Sorry for the late reply, a glass needed pushing off a table.",
    "I'd meet you at the food bowl. Say, any time before it's empty.",
    "Bold of you. I'm slow-blinking at the screen right now.",
    "Do you share boxes, or are you more of a your-box-my-box cat?",
    "My ear tufts just went up. Go on.",
]


def seed():
    """Add any missing demo cats. Returns how many were created."""
    fields = ("name", "sex", "age", "weight", "town", "coat", "eyes", "outfit", "goal", "bio")
    made = 0
    for row in CATS:
        values = dict(zip(fields, row))
        _, created = Cat.objects.get_or_create(
            name=values.pop("name"), is_demo=True, defaults=values
        )
        made += created
    return made


def respond_to_like(demo_cat, suitor):
    """About two thirds of demo cats like you back. The same pair always gets the same answer."""
    likes_back = (demo_cat.pk * 7 + suitor.pk) % 3 != 0
    Swipe.objects.get_or_create(swiper=demo_cat, target=suitor, defaults={"liked": likes_back})


def reply(match, demo_cat):
    said = match.messages.filter(sender=demo_cat).count()
    text = REPLIES[(demo_cat.pk + said) % len(REPLIES)]
    return Message.objects.create(match=match, sender=demo_cat, body=text)


def say_hello(match: Match, demo_cat):
    if not match.messages.exists():
        Message.objects.create(
            match=match, sender=demo_cat, body=f"*sniffs* Hello. I'm {demo_cat.name}."
        )
