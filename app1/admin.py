from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Categorie, Voiture, Profil,
    Reservation, Paiement, Retour,
    Historique, Notification
)


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display  = ('nom', 'description', 'created_at')
    search_fields = ('nom',)


@admin.register(Voiture)
class VoitureAdmin(admin.ModelAdmin):
    list_display   = ('marque', 'modele', 'annee', 'immatriculation',
                      'categorie', 'prix_par_jour', 'etat_badge')
    list_filter    = ('etat', 'categorie', 'marque')
    search_fields  = ('marque', 'modele', 'immatriculation')
    list_editable  = ('prix_par_jour',)

    def etat_badge(self, obj):
        colors = {
            'disponible':   'green',
            'louee':        'orange',
            'maintenance':  'gray',
            'indisponible': 'red',
        }
        color = colors.get(obj.etat, 'gray')
        return format_html(
            '<span style="color:{}; font-weight:bold;">{}</span>',
            color, obj.get_etat_display()
        )
    etat_badge.short_description = 'État'


@admin.register(Profil)
class ProfilAdmin(admin.ModelAdmin):
    list_display  = ('user', 'role', 'telephone', 'created_at')
    list_filter   = ('role',)
    search_fields = ('user__username', 'user__email')


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display   = ('id', 'client', 'voiture', 'date_debut', 'date_fin',
                      'nb_jours', 'prix_total', 'statut', 'date_creation')
    list_filter    = ('statut', 'date_debut')
    search_fields  = ('client__username', 'voiture__immatriculation')
    readonly_fields = ('prix_total', 'date_creation', 'date_maj')
    list_editable  = ('statut',)

    def nb_jours(self, obj):
        return obj.nb_jours
    nb_jours.short_description = 'Jours'


@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display  = ('id', 'reservation', 'montant', 'mode', 'statut', 'date_paiement')
    list_filter   = ('statut', 'mode')
    search_fields = ('reservation__id', 'reference')


@admin.register(Retour)
class RetourAdmin(admin.ModelAdmin):
    list_display  = ('id', 'reservation', 'date_retour_reelle', 'etat_retour', 'penalite')
    list_filter   = ('etat_retour',)


@admin.register(Historique)
class HistoriqueAdmin(admin.ModelAdmin):
    list_display  = ('date_action', 'action', 'utilisateur', 'description')
    list_filter   = ('action',)
    readonly_fields = ('date_action',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display  = ('titre', 'destinataire', 'type_notif', 'lue', 'created_at')
    list_filter   = ('type_notif', 'lue')
    search_fields = ('destinataire__username', 'titre')