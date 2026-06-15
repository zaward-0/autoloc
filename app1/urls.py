from django.urls import path
from . import views

urlpatterns = [
    
    path('',                          views.catalogue,                  name='catalogue'),
    path('voiture/<int:pk>/',         views.detail_voiture,             name='detail_voiture'),

    
    path('inscription/',              views.inscription,                name='inscription'),
    path('connexion/',                views.connexion,                  name='connexion'),
    path('deconnexion/',              views.deconnexion,                name='deconnexion'),
    path('profil/',                   views.profil,                     name='profil'),

    
    path('reserver/<int:pk>/',        views.reserver,                   name='reserver'),
    path('mes-reservations/',         views.mes_reservations,           name='mes_reservations'),
    path('annuler/<int:pk>/',         views.annuler_reservation,        name='annuler_reservation'),

    
    path('notifications/',            views.notifications,              name='notifications'),

    
    path('dashboard/',                views.dashboard,                  name='dashboard'),
    path('gestion/reservations/',     views.gestion_reservations,       name='gestion_reservations'),
    path('gestion/statut/<int:pk>/',  views.changer_statut_reservation, name='changer_statut_reservation'),
    path('gestion/paiement/<int:pk>/',views.enregistrer_paiement,       name='enregistrer_paiement'),
    path('gestion/retour/<int:pk>/',  views.enregistrer_retour,         name='enregistrer_retour'),
]