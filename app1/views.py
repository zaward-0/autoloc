from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from datetime import date
from .forms import InscriptionForm, ConnexionForm, ProfilForm
from .models import Voiture, Categorie, Reservation, Notification, Paiement, Retour, Historique
from django.contrib.auth import login, logout, update_session_auth_hash

# ── Notifications ────────────────────────────────────────────

@login_required
def notifications(request):
    notifs = Notification.objects.filter(
        destinataire=request.user
    ).select_related('reservation', 'reservation__voiture').order_by('-created_at')

    non_lues = notifs.filter(lue=False)
    nb_non_lues = non_lues.count()
    non_lues.update(lue=True)

    return render(request, 'app1/notifications.html', {
        'notifications': notifs,
        'nb_non_lues': nb_non_lues,
    })


@login_required
@require_POST
def marquer_notif_lue(request, pk):
    notif = get_object_or_404(Notification, pk=pk, destinataire=request.user)
    notif.lue = True
    notif.save(update_fields=['lue'])
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'ok'})
    return redirect('notifications')


@login_required
@require_POST
def marquer_toutes_lues(request):
    Notification.objects.filter(
        destinataire=request.user, lue=False
    ).update(lue=True)
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'ok'})
    return redirect('notifications')


@login_required
def notif_count_api(request):
    count = Notification.objects.filter(
        destinataire=request.user, lue=False
    ).count()
    return JsonResponse({'count': count})


# ── Auth ─────────────────────────────────────────────────────

def inscription(request):
    if request.user.is_authenticated:
        return redirect('catalogue')
    if request.method == 'POST':
        form = InscriptionForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Bienvenue {user.first_name} ! Votre compte a été créé.")
            return redirect('catalogue')
    else:
        form = InscriptionForm()
    return render(request, 'app1/inscription.html', {'form': form})


def connexion(request):
    if request.user.is_authenticated:
        return redirect('catalogue')
    if request.method == 'POST':
        form = ConnexionForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Bienvenue {user.first_name} !")
            next_url = request.GET.get('next', 'catalogue')
            return redirect(next_url)
        else:
            messages.error(request, "Nom d'utilisateur ou mot de passe incorrect.")
    else:
        form = ConnexionForm(request)
    return render(request, 'app1/connexion.html', {'form': form})


def deconnexion(request):
    logout(request)
    messages.info(request, "Vous avez été déconnecté.")
    return redirect('connexion')


# ── Profil ───────────────────────────────────────────────────

@login_required
def profil(request):
    profil_obj = request.user.profil
    if request.method == 'POST':
        form = ProfilForm(request.POST, request.FILES,
                          instance=profil_obj, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour avec succès.")
            return redirect('profil')
    else:
        form = ProfilForm(instance=profil_obj, user=request.user)
    return render(request, 'app1/profil.html', {'form': form})


# ── Catalogue ────────────────────────────────────────────────

def catalogue(request):
    voitures   = Voiture.objects.filter(etat='disponible')
    categories = Categorie.objects.all()

    categorie_id = request.GET.get('categorie')
    recherche    = request.GET.get('q')

    if categorie_id:
        voitures = voitures.filter(categorie_id=categorie_id)
    if recherche:
        voitures = (voitures.filter(marque__icontains=recherche) |
                    voitures.filter(modele__icontains=recherche))

    return render(request, 'app1/catalogue.html', {
        'voitures':   voitures,
        'categories': categories,
        'recherche':  recherche,
    })


def detail_voiture(request, pk):
    voiture = get_object_or_404(Voiture, pk=pk)
    return render(request, 'app1/detail_voiture.html', {'voiture': voiture})


# ── Réservations client ──────────────────────────────────────

@login_required
def reserver(request, pk):
    voiture = get_object_or_404(Voiture, pk=pk, etat='disponible')

    if request.method == 'POST':
        date_debut = request.POST.get('date_debut')
        date_fin   = request.POST.get('date_fin')

        try:
            d_debut = date.fromisoformat(date_debut)
            d_fin   = date.fromisoformat(date_fin)
        except (ValueError, TypeError):
            messages.error(request, "Dates invalides.")
            return redirect('reserver', pk=pk)

        if d_fin <= d_debut:
            messages.error(request, "La date de fin doit être après la date de début.")
            return redirect('reserver', pk=pk)

        if d_debut < timezone.now().date():
            messages.error(request, "La date de début ne peut pas être dans le passé.")
            return redirect('reserver', pk=pk)

        conflits = Reservation.objects.filter(
            voiture=voiture,
            statut__in=['validee', 'en_cours'],
            date_debut__lt=d_fin,
            date_fin__gt=d_debut,
        )
        if conflits.exists():
            messages.error(request, "Cette voiture est déjà réservée pour cette période.")
            return redirect('reserver', pk=pk)

        nb_jours   = (d_fin - d_debut).days
        prix_total = nb_jours * voiture.prix_par_jour

        Reservation.objects.create(
            client=request.user,
            voiture=voiture,
            date_debut=d_debut,
            date_fin=d_fin,
            prix_total=prix_total,
            statut='en_attente',
        )

        messages.success(request,
            f"Réservation soumise ! Durée : {nb_jours} jour(s) — Total : {prix_total} MAD.")
        return redirect('mes_reservations')

    return render(request, 'app1/reserver.html', {'voiture': voiture})


@login_required
def mes_reservations(request):
    reservations = Reservation.objects.filter(
        client=request.user
    ).order_by('-date_creation')
    return render(request, 'app1/mes_reservations.html', {
        'reservations': reservations,
    })


@login_required
def annuler_reservation(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk, client=request.user)
    if reservation.statut in ('en_attente', 'validee'):
        reservation.statut = 'annulee'
        reservation.save()
        messages.success(request, "Réservation annulée avec succès.")
    else:
        messages.error(request, "Impossible d'annuler cette réservation.")
    return redirect('mes_reservations')


# ── Dashboard gestionnaire ───────────────────────────────────

@login_required
def dashboard(request):
    if not request.user.profil.est_gestionnaire:
        messages.error(request, "Accès refusé.")
        return redirect('catalogue')

    context = {
        'nb_voitures':           Voiture.objects.count(),
        'nb_disponibles':        Voiture.objects.filter(etat='disponible').count(),
        'nb_en_attente':         Reservation.objects.filter(statut='en_attente').count(),
        'nb_en_cours':           Reservation.objects.filter(statut='en_cours').count(),
        'nb_terminees':          Reservation.objects.filter(statut='terminee').count(),
        'reservations_recentes': Reservation.objects.order_by('-date_creation')[:10],
        'historique_recent':     Historique.objects.order_by('-date_action')[:10],
    }
    return render(request, 'app1/dashboard.html', context)


@login_required
def gestion_reservations(request):
    if not request.user.profil.est_gestionnaire:
        messages.error(request, "Accès refusé.")
        return redirect('catalogue')

    reservations = Reservation.objects.all().order_by('-date_creation')
    return render(request, 'app1/gestion_reservations.html', {
        'reservations': reservations,
    })


@login_required
def changer_statut_reservation(request, pk):
    if not request.user.profil.est_gestionnaire:
        messages.error(request, "Accès refusé.")
        return redirect('catalogue')

    reservation = get_object_or_404(Reservation, pk=pk)

    if request.method == 'POST':
        nouveau_statut = request.POST.get('statut')
        statuts_valides = ['validee', 'refusee', 'en_cours', 'terminee', 'annulee']
        if nouveau_statut in statuts_valides:
            reservation.statut = nouveau_statut
            reservation.traite_par = request.user
            reservation.save()
            messages.success(request, f"Statut mis à jour : {reservation.get_statut_display()}")
        else:
            messages.error(request, "Statut invalide.")

    return redirect('gestion_reservations')


@login_required
def enregistrer_paiement(request, pk):
    if not request.user.profil.est_gestionnaire:
        messages.error(request, "Accès refusé.")
        return redirect('catalogue')

    reservation = get_object_or_404(Reservation, pk=pk)

    if request.method == 'POST':
        mode = request.POST.get('mode', 'especes')
        paiement, created = Paiement.objects.get_or_create(
            reservation=reservation,
            defaults={
                'montant': reservation.prix_total,
                'mode': mode,
                'statut': 'effectue',
                'date_paiement': timezone.now(),
            }
        )
        if not created:
            paiement.statut = 'effectue'
            paiement.mode = mode
            paiement.date_paiement = timezone.now()
            paiement.save()
        messages.success(request, f"Paiement de {reservation.prix_total} MAD enregistré.")

    return redirect('gestion_reservations')


@login_required
def enregistrer_retour(request, pk):
    if not request.user.profil.est_gestionnaire:
        messages.error(request, "Accès refusé.")
        return redirect('catalogue')

    reservation = get_object_or_404(Reservation, pk=pk)

    if request.method == 'POST':
        etat_retour = request.POST.get('etat_retour', 'bon')
        remarque    = request.POST.get('remarque', '')
        penalite    = int(request.POST.get('penalite', 0) or 0)

        Retour.objects.get_or_create(
            reservation=reservation,
            defaults={
                'date_retour_reelle': date.today(),
                'etat_retour': etat_retour,
                'remarque': remarque,
                'penalite': penalite,
                'enregistre_par': request.user,
            }
        )
        reservation.statut = 'terminee'
        reservation.save()
        messages.success(request, "Retour enregistré avec succès.")

    return redirect('gestion_reservations')

@login_required
def changer_mot_de_passe(request):
    if request.method == 'POST':
        ancien_mdp   = request.POST.get('ancien_mdp')
        nouveau_mdp1 = request.POST.get('nouveau_mdp1')
        nouveau_mdp2 = request.POST.get('nouveau_mdp2')

        if not request.user.check_password(ancien_mdp):
            messages.error(request, "Mot de passe actuel incorrect.")
        elif nouveau_mdp1 != nouveau_mdp2:
            messages.error(request, "Les nouveaux mots de passe ne correspondent pas.")
        elif len(nouveau_mdp1) < 8:
            messages.error(request, "Le mot de passe doit contenir au moins 8 caractères.")
        else:
            request.user.set_password(nouveau_mdp1)
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, "Mot de passe changé avec succès !")
            return redirect('profil')

    return render(request, 'app1/changer_mot_de_passe.html')