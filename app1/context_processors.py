def unread_notifications_count(request):
    if request.user.is_authenticated:
        return {
            'unread_notifs_count': request.user.notifications.filter(lue=False).count()
        }
    return {'unread_notifs_count': 0}

from .models import Notification


def notifications_non_lues(request):
    """
    Injecte `nb_notifs_non_lues` dans tous les templates.
    Utilisé pour afficher le badge rouge dans la navbar.

    Ajouter dans settings.py → TEMPLATES[0]['OPTIONS']['context_processors'] :
        'app1.context_processors.notifications_non_lues',
    """
    if request.user.is_authenticated:
        count = Notification.objects.filter(
            destinataire=request.user, lue=False
        ).count()
        return {'nb_notifs_non_lues': count}
    return {'nb_notifs_non_lues': 0}