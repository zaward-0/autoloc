from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError



class Categorie(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ['nom']

    def __str__(self):
        return self.nom



class Voiture(models.Model):
    ETAT_CHOICES = [
        ('disponible', 'Disponible'),
        ('louee',      'Louée'),
        ('maintenance','En maintenance'),
        ('indisponible','Indisponible'),
    ]

    categorie       = models.ForeignKey(Categorie, on_delete=models.SET_NULL,
                                        null=True, blank=True,
                                        related_name='voitures')
    marque          = models.CharField(max_length=100)
    modele          = models.CharField(max_length=100)
    annee           = models.PositiveIntegerField()
    immatriculation = models.CharField(max_length=50, unique=True)
    description     = models.TextField(blank=True)
    image           = models.ImageField(upload_to='voitures/', blank=True, null=True)
    prix_par_jour   = models.DecimalField(max_digits=10, decimal_places=2)
    etat            = models.CharField(max_length=20, choices=ETAT_CHOICES,
                                       default='disponible')
    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Voiture"
        verbose_name_plural = "Voitures"
        ordering = ['marque', 'modele']

    def __str__(self):
        return f"{self.marque} {self.modele} ({self.immatriculation})"

    @property
    def est_disponible(self):
        return self.etat == 'disponible'



class Profil(models.Model):
    ROLE_CHOICES = [
        ('client',       'Client'),
        ('gestionnaire', 'Gestionnaire'),
        ('admin',        'Administrateur'),
    ]

    user      = models.OneToOneField(User, on_delete=models.CASCADE,
                                     related_name='profil')
    role      = models.CharField(max_length=20, choices=ROLE_CHOICES,
                                 default='client')
    telephone = models.CharField(max_length=20, blank=True)
    adresse   = models.TextField(blank=True)
    avatar    = models.ImageField(upload_to='avatars/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Profil"
        verbose_name_plural = "Profils"

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.role})"

    @property
    def est_admin(self):
        return self.role == 'admin'

    @property
    def est_gestionnaire(self):
        return self.role in ('admin', 'gestionnaire')



class Reservation(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('validee',    'Validée'),
        ('refusee',    'Refusée'),
        ('en_cours',   'En cours'),
        ('terminee',   'Terminée'),
        ('annulee',    'Annulée'),
    ]

    client        = models.ForeignKey(User, on_delete=models.CASCADE,
                                      related_name='reservations')
    voiture       = models.ForeignKey(Voiture, on_delete=models.PROTECT,
                                      related_name='reservations')
    date_debut    = models.DateField()
    date_fin      = models.DateField()
    statut        = models.CharField(max_length=20, choices=STATUT_CHOICES,
                                     default='en_attente')
    prix_total    = models.DecimalField(max_digits=10, decimal_places=2,
                                        blank=True, null=True)
    remarque      = models.TextField(blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_maj      = models.DateTimeField(auto_now=True)
    traite_par    = models.ForeignKey(User, on_delete=models.SET_NULL,
                                      null=True, blank=True,
                                      related_name='reservations_traitees')

    class Meta:
        verbose_name = "Réservation"
        verbose_name_plural = "Réservations"
        ordering = ['-date_creation']

    def __str__(self):
        return f"Réservation #{self.pk} — {self.client.username} / {self.voiture}"

    def clean(self):
        
        if self.date_debut and self.date_fin:
            if self.date_fin <= self.date_debut:
                raise ValidationError("La date de fin doit être postérieure à la date de début.")
            if self.date_debut < timezone.now().date():
                raise ValidationError("La date de début ne peut pas être dans le passé.")

        
        if self.voiture_id and self.date_debut and self.date_fin:
            conflits = Reservation.objects.filter(
                voiture=self.voiture,
                statut__in=['validee', 'en_cours'],
                date_debut__lt=self.date_fin,
                date_fin__gt=self.date_debut,
            ).exclude(pk=self.pk)
            if conflits.exists():
                raise ValidationError("Cette voiture est déjà réservée pour cette période.")

    def save(self, *args, **kwargs):
        
        if self.date_debut and self.date_fin and self.voiture_id:
            nb_jours = (self.date_fin - self.date_debut).days
            self.prix_total = nb_jours * self.voiture.prix_par_jour
        super().save(*args, **kwargs)

    @property
    def nb_jours(self):
        if self.date_debut and self.date_fin:
            return (self.date_fin - self.date_debut).days
        return 0





class Paiement(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('effectue',   'Effectué'),
        ('rembourse',  'Remboursé'),
        ('echec',      'Échec'),
    ]
    MODE_CHOICES = [
        ('especes',  'Espèces'),
        ('carte',    'Carte bancaire'),
        ('virement', 'Virement'),
        ('cheque',   'Chèque'),
    ]

    reservation  = models.OneToOneField(Reservation, on_delete=models.CASCADE,
                                        related_name='paiement')
    montant      = models.DecimalField(max_digits=10, decimal_places=2)
    statut       = models.CharField(max_length=20, choices=STATUT_CHOICES,
                                    default='en_attente')
    mode         = models.CharField(max_length=20, choices=MODE_CHOICES,
                                    default='especes')
    date_paiement = models.DateTimeField(blank=True, null=True)
    reference    = models.CharField(max_length=100, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"

    def __str__(self):
        return f"Paiement #{self.pk} — {self.montant} MAD ({self.statut})"





class Retour(models.Model):
    ETAT_CHOICES = [
        ('bon',       'Bon état'),
        ('deteriore', 'Détérioré'),
        ('accident',  'Accidenté'),
    ]

    reservation        = models.OneToOneField(Reservation, on_delete=models.CASCADE,
                                              related_name='retour')
    date_retour_reelle = models.DateField()
    etat_retour        = models.CharField(max_length=20, choices=ETAT_CHOICES,
                                          default='bon')
    remarque           = models.TextField(blank=True)
    penalite           = models.DecimalField(max_digits=10, decimal_places=2,
                                             default=0)
    enregistre_par     = models.ForeignKey(User, on_delete=models.SET_NULL,
                                           null=True, blank=True,
                                           related_name='retours_enregistres')
    created_at         = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Retour"
        verbose_name_plural = "Retours"

    def __str__(self):
        return f"Retour — Réservation #{self.reservation.pk}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        
        voiture = self.reservation.voiture
        voiture.etat = 'disponible'
        voiture.save()





class Historique(models.Model):
    ACTION_CHOICES = [
        ('creation_reservation',   'Création réservation'),
        ('validation_reservation', 'Validation réservation'),
        ('refus_reservation',      'Refus réservation'),
        ('annulation_reservation', 'Annulation réservation'),
        ('debut_location',         'Début location'),
        ('enregistrement_paiement','Enregistrement paiement'),
        ('enregistrement_retour',  'Enregistrement retour'),
        ('modification_voiture',   'Modification voiture'),
        ('autre',                  'Autre'),
    ]

    action       = models.CharField(max_length=50, choices=ACTION_CHOICES)
    description  = models.TextField()
    utilisateur  = models.ForeignKey(User, on_delete=models.SET_NULL,
                                     null=True, blank=True,
                                     related_name='historique')
    reservation  = models.ForeignKey(Reservation, on_delete=models.SET_NULL,
                                     null=True, blank=True,
                                     related_name='historique')
    date_action  = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Historique"
        verbose_name_plural = "Historiques"
        ordering = ['-date_action']

    def __str__(self):
        return f"[{self.date_action:%d/%m/%Y %H:%M}] {self.get_action_display()}"





class Notification(models.Model):
    TYPE_CHOICES = [
        ('info',    'Information'),
        ('succes',  'Succès'),
        ('alerte',  'Alerte'),
        ('erreur',  'Erreur'),
    ]

    destinataire = models.ForeignKey(User, on_delete=models.CASCADE,
                                     related_name='notifications')
    type_notif   = models.CharField(max_length=20, choices=TYPE_CHOICES,
                                    default='info')
    titre        = models.CharField(max_length=200)
    message      = models.TextField()
    lue          = models.BooleanField(default=False)
    reservation  = models.ForeignKey(Reservation, on_delete=models.SET_NULL,
                                     null=True, blank=True,
                                     related_name='notifications')
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.type_notif}] {self.titre} → {self.destinataire.username}"