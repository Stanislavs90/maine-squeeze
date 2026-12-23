from .models import Cat, Message


def site(request):
    """Header data for every page: theme, current cat and unread count."""
    data = {"redheads_only": request.session.get("redheads_only", False), "me": None, "unread": 0}
    if request.user.is_authenticated:
        me = Cat.objects.filter(owner=request.user).first()
        if me:
            data["me"] = me
            data["unread"] = (
                Message.objects.filter(match__in=me.matches, read=False).exclude(sender=me).count()
            )
    return data
