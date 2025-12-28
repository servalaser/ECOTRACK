from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.core.exceptions import ValidationError
import statistics

# Create your models here.

def validate_date_not_future(value):
    """Valide que la date n'est pas dans le futur"""
    if value > timezone.now().date():
        raise ValidationError('La date ne peut pas être dans le futur.')

class Enqueteur(models.Model):
    """Modèle pour les enquêteurs"""
    nom_complet = models.CharField(max_length=200, verbose_name="Nom complet")
    matricule = models.CharField(max_length=50, unique=True, verbose_name="Matricule")
    telephone = models.CharField(max_length=20, verbose_name="Téléphone")
    email = models.EmailField(verbose_name="Email")
    institution = models.CharField(max_length=200, verbose_name="Institution")
    date_creation = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Enquêteur"
        verbose_name_plural = "Enquêteurs"
        ordering = ['nom_complet']
    
    def __str__(self):
        return f"{self.nom_complet} ({self.matricule})"
    
    def nombre_enquetes(self):
        return self.enquetes.count()
    
    def nombre_releves(self):
        return sum(e.repondants.count() for e in self.enquetes.all())

class Enquete(models.Model):
    """Modèle pour une session d'enquête"""
    STATUT_CHOICES = [
        ('en_attente', 'En attente de validation'),
        ('approuvee', 'Approuvée'),
        ('rejetee', 'Rejetée'),
    ]
    
    enqueteur = models.ForeignKey(Enqueteur, on_delete=models.CASCADE, related_name='enquetes')
    date_enquete = models.DateField(verbose_name="Date de l'enquête")
    heure_debut = models.TimeField(verbose_name="Heure de début")
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, 
                              default='en_attente', verbose_name="Statut")
    motif_rejet = models.TextField(blank=True, null=True, 
                                   verbose_name="Motif du rejet")
    date_validation = models.DateTimeField(blank=True, null=True)
    validee_par = models.CharField(max_length=200, blank=True, null=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Enquête"
        verbose_name_plural = "Enquêtes"
        ordering = ['-date_enquete', '-heure_debut']
    
    def __str__(self):
        return f"Enquête du {self.date_enquete} par {self.enqueteur.nom_complet} - {self.get_statut_display()}"

class Repondant(models.Model):
    """Modèle pour les répondants"""
    STATUT_CHOICES = [
        ('etudiant', 'Étudiant'),
        ('travailleur', 'Jeune travailleur'),
        ('commercant', 'Commerçant / Prestataire de services'),
        ('resident', 'Résident du quartier'),
        ('autre', 'Autre'),
    ]
    
    SEXE_CHOICES = [
        ('M', 'Masculin'),
        ('F', 'Féminin'),
    ]
    
    enquete = models.ForeignKey(Enquete, on_delete=models.CASCADE, related_name='repondants')
    nom = models.CharField(max_length=200, blank=True, null=True, verbose_name="Nom (optionnel)")
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, verbose_name="Statut")
    etablissement = models.CharField(max_length=200, blank=True, null=True, 
                                    verbose_name="Établissement (si étudiant)")
    age = models.PositiveIntegerField(verbose_name="Âge")
    sexe = models.CharField(max_length=1, choices=SEXE_CHOICES, verbose_name="Sexe")
    quartier_residence = models.CharField(max_length=200, verbose_name="Quartier de résidence")
    telephone = models.CharField(max_length=20, blank=True, null=True, 
                                verbose_name="Téléphone (optionnel)")
    date_creation = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Répondant"
        verbose_name_plural = "Répondants"
        ordering = ['-date_creation']
    
    def __str__(self):
        nom_affiche = self.nom if self.nom else f"Anonyme-{self.id}"
        return f"{nom_affiche} - {self.get_statut_display()}"
    
    def nombre_depenses(self):
        return self.depenses.count()

class Depense(models.Model):
    """Modèle pour les dépenses"""
    TYPE_CHOICES = [
        ('transport', 'Transport'),
        ('logement', 'Logement'),
        ('restauration', 'Restauration'),
        ('services', 'Services'),
    ]
    
    repondant = models.ForeignKey(Repondant, on_delete=models.CASCADE, related_name='depenses')
    type_depense = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="Type de dépense")
    description = models.TextField(verbose_name="Description précise")
    lieu_etablissement = models.CharField(max_length=200, verbose_name="Lieu/Établissement")
    quartier = models.CharField(max_length=200, verbose_name="Quartier")
    montant = models.DecimalField(max_digits=10, decimal_places=2, 
                                  validators=[MinValueValidator(0.01)],
                                  verbose_name="Montant (FCFA)")
    date_depense = models.DateField(validators=[validate_date_not_future],
                                   verbose_name="Date de la dépense")
    commentaire = models.TextField(blank=True, null=True, verbose_name="Commentaire")
    photo = models.ImageField(upload_to='photos/%Y/%m/', blank=True, null=True, 
                             verbose_name="Photo justificative")
    
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Dépense"
        verbose_name_plural = "Dépenses"
        ordering = ['-date_depense']
        indexes = [
            models.Index(fields=['type_depense', 'quartier']),
            models.Index(fields=['date_depense']),
        ]
    
    def __str__(self):
        return f"{self.get_type_depense_display()} - {self.montant} FCFA ({self.quartier})"
    
    def clean(self):
        """Validation personnalisée"""
        super().clean()
        if self.montant <= 0:
            raise ValidationError({'montant': 'Le montant doit être supérieur à 0.'})
        if self.date_depense > timezone.now().date():
            raise ValidationError({'date_depense': 'La date ne peut pas être dans le futur.'})





class Anomalie(models.Model):
    """Modèle pour gérer les anomalies détectées"""
    TYPE_ANOMALIE_CHOICES = [
        ('valeur_aberrante', 'Valeur aberrante (statistique)'),
        ('doublon', 'Doublon potentiel'),
        ('incoherence', 'Incohérence dans les données'),
        ('manuel', 'Marquée manuellement'),
    ]
    
    STATUT_CHOICES = [
        ('detectee', 'Détectée'),
        ('validee', 'Validée (vraie anomalie)'),
        ('rejetee', 'Rejetée (donnée correcte)'),
        ('corrigee', 'Corrigée'),
    ]
    
    depense = models.ForeignKey(Depense, on_delete=models.CASCADE, related_name='anomalies')
    type_anomalie = models.CharField(max_length=20, choices=TYPE_ANOMALIE_CHOICES, 
                                    verbose_name="Type d'anomalie")
    description = models.TextField(verbose_name="Description de l'anomalie")
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, 
                             default='detectee', verbose_name="Statut")
    explication = models.TextField(blank=True, null=True, 
                                  verbose_name="Explication/Justification")
    detectee_par = models.CharField(max_length=100, default='Système', 
                                   verbose_name="Détectée par")
    date_detection = models.DateTimeField(auto_now_add=True)
    date_traitement = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        verbose_name = "Anomalie"
        verbose_name_plural = "Anomalies"
        ordering = ['-date_detection']
    
    def __str__(self):
        return f"Anomalie {self.get_type_anomalie_display()} - {self.depense}"