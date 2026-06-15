from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Profil, Reservation, Paiement, Retour, Historique, Notification



@receiver(post_save, sender=User)
def creer_profil(sender, instance, created, **kwargs):
    if created:
        Profil.objects.create(user=instance)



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
            description=f"Réservation créée par {instance.client.username} "
                        f"pour {instance.voiture} "
                        f"du {instance.date_debut} au {instance.date_fin}.",
            utilisateur=instance.client,
            reservation=instance,
        )
        Notification.objects.create(
            destinataire=instance.client,
            type_notif='info',
            titre='Réservation soumise',
            message=f"Votre réservation pour {instance.voiture} est en attente de validation.",
            reservation=instance,
        )
        return

    ancien = getattr(instance, '_ancien_statut', None)
    nouveau = instance.statut

    if ancien and ancien != nouveau:
        actions_map = {
            'validee':    ('validation_reservation', 'succes',  'Réservation validée'),
            'refusee':    ('refus_reservation',      'alerte',  'Réservation refusée'),
            'annulee':    ('annulation_reservation',  'alerte',  'Réservation annulée'),
            'en_cours':   ('debut_location',          'info',    'Location démarrée'),
            'terminee':   ('enregistrement_retour',   'succes',  'Location terminée'),
        }
        if nouveau in actions_map:
            action_code, notif_type, notif_titre = actions_map[nouveau]
            Historique.objects.create(
                action=action_code,
                description=f"Statut changé de '{ancien}' à '{nouveau}' "
                            f"pour réservation #{instance.pk}.",
                utilisateur=instance.traite_par,
                reservation=instance,
            )
            Notification.objects.create(
                destinataire=instance.client,
                type_notif=notif_type,
                titre=notif_titre,
                message=f"Votre réservation #{instance.pk} pour {instance.voiture} "
                        f"est maintenant : {instance.get_statut_display()}.",
                reservation=instance,
            )



@receiver(post_save, sender=Paiement)
def historique_paiement(sender, instance, created, **kwargs):
    if instance.statut == 'effectue':
        Historique.objects.create(
            action='enregistrement_paiement',
            description=f"Paiement de {instance.montant} MAD effectué "
                        f"pour réservation #{instance.reservation.pk} "
                        f"(mode: {instance.get_mode_display()}).",
            utilisateur=instance.reservation.client,
            reservation=instance.reservation,
        )



@receiver(post_save, sender=Retour)
def historique_retour(sender, instance, created, **kwargs):
    if created:
        Historique.objects.create(
            action='enregistrement_retour',
            description=f"Retour enregistré pour réservation #{instance.reservation.pk}. "
                        f"État: {instance.get_etat_retour_display()}. "
                        f"Pénalité: {instance.penalite} MAD.",
            utilisateur=instance.enregistre_par,
            reservation=instance.reservation,
        )