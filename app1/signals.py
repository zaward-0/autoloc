from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings
from .models import Profil, Reservation, Paiement, Retour, Historique, Notification


# ──────────────────────────────────────────────
# Email optionnel
# ──────────────────────────────────────────────

def envoyer_email_notification(notif):
    if not getattr(settings, 'NOTIFICATIONS_EMAIL_ENABLED', False):
        return
    email = notif.destinataire.email
    if not email:
        return
    try:
        send_mail(
            subject=f"[Location Voitures] {notif.titre}",
            message=notif.message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=True,
        )
    except Exception:
        pass


# ──────────────────────────────────────────────
# Création automatique du profil
# ──────────────────────────────────────────────

@receiver(post_save, sender=User)
def creer_profil(sender, instance, created, **kwargs):
    if created:
        Profil.objects.get_or_create(user=instance)


# ──────────────────────────────────────────────
# Réservation
# ──────────────────────────────────────────────

@receiver(pre_save, sender=Reservation)
def sauvegarder_ancien_statut(sender, instance, **kwargs):
    if instance.pk:
        try:
            instance._ancien_statut = Reservation.objects.get(pk=instance.pk).statut
        except Reservation.DoesNotExist:
            instance._ancien_statut = None
    else:
        instance._ancien_statut = None


@receiver(post_save, sender=Reservation)
def historique_reservation(sender, instance, created, **kwargs):
    if created:
        Historique.objects.create(
            action='creation_reservation',
            description=(
                f"Réservation créée par {instance.client.username} "
                f"pour {instance.voiture} "
                f"du {instance.date_debut} au {instance.date_fin}."
            ),
            utilisateur=instance.client,
            reservation=instance,
        )
        notif = Notification.objects.create(
            destinataire=instance.client,
            type_notif='info',
            titre='Réservation soumise',
            message=(
                f"Votre réservation pour {instance.voiture} "
                f"du {instance.date_debut} au {instance.date_fin} "
                f"est en attente de validation."
            ),
            reservation=instance,
        )
        envoyer_email_notification(notif)
        return

    ancien  = getattr(instance, '_ancien_statut', None)
    nouveau = instance.statut

    if ancien and ancien != nouveau:
        actions_map = {
            'validee':  ('validation_reservation', 'succes', 'Réservation validée'),
            'refusee':  ('refus_reservation',      'alerte', 'Réservation refusée'),
            'annulee':  ('annulation_reservation', 'alerte', 'Réservation annulée'),
            'en_cours': ('debut_location',          'info',   'Location démarrée'),
            'terminee': ('enregistrement_retour',   'succes', 'Location terminée'),
        }
        if nouveau in actions_map:
            action_code, notif_type, notif_titre = actions_map[nouveau]
            Historique.objects.create(
                action=action_code,
                description=(
                    f"Statut changé de '{ancien}' à '{nouveau}' "
                    f"pour réservation #{instance.pk}."
                ),
                utilisateur=instance.traite_par,
                reservation=instance,
            )
            notif = Notification.objects.create(
                destinataire=instance.client,
                type_notif=notif_type,
                titre=notif_titre,
                message=(
                    f"Votre réservation #{instance.pk} pour {instance.voiture} "
                    f"est maintenant : {instance.get_statut_display()}."
                ),
                reservation=instance,
            )
            envoyer_email_notification(notif)


# ──────────────────────────────────────────────
# Paiement
# ──────────────────────────────────────────────

@receiver(pre_save, sender=Paiement)
def sauvegarder_ancien_statut_paiement(sender, instance, **kwargs):
    if instance.pk:
        try:
            instance._ancien_statut_paiement = Paiement.objects.get(pk=instance.pk).statut
        except Paiement.DoesNotExist:
            instance._ancien_statut_paiement = None
    else:
        instance._ancien_statut_paiement = None


@receiver(post_save, sender=Paiement)
def historique_paiement(sender, instance, created, **kwargs):
    ancien = getattr(instance, '_ancien_statut_paiement', None)
    if instance.statut == 'effectue' and (created or ancien != 'effectue'):
        Historique.objects.create(
            action='enregistrement_paiement',
            description=(
                f"Paiement de {instance.montant} MAD effectué "
                f"pour réservation #{instance.reservation.pk} "
                f"(mode: {instance.get_mode_display()})."
            ),
            utilisateur=instance.reservation.client,
            reservation=instance.reservation,
        )
        notif = Notification.objects.create(
            destinataire=instance.reservation.client,
            type_notif='succes',
            titre='Paiement confirmé',
            message=(
                f"Votre paiement de {instance.montant} MAD "
                f"pour la réservation #{instance.reservation.pk} a bien été enregistré."
            ),
            reservation=instance.reservation,
        )
        envoyer_email_notification(notif)


# ──────────────────────────────────────────────
# Retour
# ──────────────────────────────────────────────

@receiver(post_save, sender=Retour)
def historique_retour(sender, instance, created, **kwargs):
    if created:
        Historique.objects.create(
            action='enregistrement_retour',
            description=(
                f"Retour enregistré pour réservation #{instance.reservation.pk}. "
                f"État: {instance.get_etat_retour_display()}. "
                f"Pénalité: {instance.penalite} MAD."
            ),
            utilisateur=instance.enregistre_par,
            reservation=instance.reservation,
        )
        msg = (
            f"Le retour de votre véhicule pour la réservation "
            f"#{instance.reservation.pk} a été enregistré. "
            f"État : {instance.get_etat_retour_display()}."
        )
        if instance.penalite and instance.penalite > 0:
            msg += f" Une pénalité de {instance.penalite} MAD a été appliquée."

        notif = Notification.objects.create(
            destinataire=instance.reservation.client,
            type_notif='alerte' if instance.etat_retour != 'bon' or instance.penalite else 'succes',
            titre='Retour enregistré',
            message=msg,
            reservation=instance.reservation,
        )
        envoyer_email_notification(notif)