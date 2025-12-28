from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Enqueteur, Enquete, Repondant, Depense

class EnqueteurForm(forms.ModelForm):
    """Formulaire pour les enquêteurs"""
    class Meta:
        model = Enqueteur
        fields = ['nom_complet', 'matricule', 'telephone', 'email', 'institution']
        widgets = {
            'nom_complet': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: NKOMO Jean Paul'
            }),
            'matricule': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: ENQ-001'
            }),
            'telephone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: 237 6XX XX XX XX'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: enqueteur@issea.cm'
            }),
            'institution': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: ISSEA'
            }),
        }

class EnqueteForm(forms.ModelForm):
    """Formulaire pour créer une enquête"""
    class Meta:
        model = Enquete
        fields = ['enqueteur', 'date_enquete', 'heure_debut']
        widgets = {
            'enqueteur': forms.Select(attrs={'class': 'form-control'}),
            'date_enquete': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'heure_debut': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
        }
    
    def clean_date_enquete(self):
        date = self.cleaned_data.get('date_enquete')
        if date and date > timezone.now().date():
            raise ValidationError("La date de l'enquête ne peut pas être dans le futur.")
        return date

class RepondantForm(forms.ModelForm):
    """Formulaire pour les répondants"""
    class Meta:
        model = Repondant
        fields = ['nom', 'statut', 'etablissement', 'age', 'sexe', 
                  'quartier_residence', 'telephone']
        widgets = {
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: MBALLA Marie (optionnel)'
            }),
            'statut': forms.Select(attrs={'class': 'form-control'}),
            'etablissement': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Université de Douala (si étudiant)'
            }),
            'age': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: 22',
                'min': '1'
            }),
            'sexe': forms.Select(attrs={'class': 'form-control'}),
            'quartier_residence': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Makepe, Bonamoussadi, Akwa'
            }),
            'telephone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: 237 6XX XX XX XX (optionnel)'
            }),
        }
    
    def clean_age(self):
        age = self.cleaned_data.get('age')
        if age and (age < 1 or age > 120):
            raise ValidationError("L'âge doit être compris entre 1 et 120 ans.")
        return age

class DepenseForm(forms.ModelForm):
    """Formulaire pour les dépenses"""
    class Meta:
        model = Depense
        fields = ['type_depense', 'description', 'lieu_etablissement', 
                  'quartier', 'montant', 'date_depense', 'commentaire', 'photo']
        widgets = {
            'type_depense': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Décrivez en détail la dépense effectuée'
            }),
            'lieu_etablissement': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Restaurant Le Palais, Marché Central'
            }),
            'quartier': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Akwa, Bonabéri, Makepe'
            }),
            'montant': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: 1500',
                'step': '0.01',
                'min': '0.01'
            }),
            'date_depense': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'commentaire': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Observations, qualité, négociation... (optionnel)'
            }),
            'photo': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
        }
    
    def clean_montant(self):
        montant = self.cleaned_data.get('montant')
        if montant and montant <= 0:
            raise ValidationError("Le montant doit être supérieur à 0 FCFA.")
        return montant
    
    def clean_date_depense(self):
        date = self.cleaned_data.get('date_depense')
        if date and date > timezone.now().date():
            raise ValidationError("La date de la dépense ne peut pas être dans le futur.")
        return date

# Formulaire pour les 4 types de dépenses en une seule fois
class QuatreDepensesForm(forms.Form):
    """Formulaire pour collecter les 4 types de dépenses pour un répondant"""
    
    # TRANSPORT
    transport_description = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 'rows': 2,
            'placeholder': 'Ex: Course en moto-taxi de Makepe vers Bonamoussadi'
        }),
        label="Description"
    )
    transport_lieu = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: Station de moto Makepe'
        }),
        label="Lieu/Établissement"
    )
    transport_quartier = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: Makepe'
        }),
        label="Quartier"
    )
    transport_montant = forms.DecimalField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: 200',
            'step': '0.01'
        }),
        label="Montant (FCFA)",
        min_value=0.01
    )
    transport_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label="Date"
    )
    transport_commentaire = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 'rows': 2,
            'placeholder': 'Observations (optionnel)'
        }),
        required=False,
        label="Commentaire"
    )
    transport_photo = forms.ImageField(
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*'
        }),
        required=False,
        label="Photo"
    )
    
    # LOGEMENT
    logement_description = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 'rows': 2,
            'placeholder': 'Ex: Loyer mensuel pour studio'
        }),
        label="Description"
    )
    logement_lieu = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: Résidence Les Cocotiers'
        }),
        label="Lieu/Établissement"
    )
    logement_quartier = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: Bonamoussadi'
        }),
        label="Quartier"
    )
    logement_montant = forms.DecimalField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: 35000',
            'step': '0.01'
        }),
        label="Montant (FCFA)",
        min_value=0.01
    )
    logement_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label="Date"
    )
    logement_commentaire = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 'rows': 2,
            'placeholder': 'Observations (optionnel)'
        }),
        required=False,
        label="Commentaire"
    )
    logement_photo = forms.ImageField(
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*'
        }),
        required=False,
        label="Photo"
    )
    
    # RESTAURATION
    restauration_description = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 'rows': 2,
            'placeholder': 'Ex: Repas du midi (riz sauce tomate)'
        }),
        label="Description"
    )
    restauration_lieu = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: Restaurant Chez Tantine'
        }),
        label="Lieu/Établissement"
    )
    restauration_quartier = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: Akwa'
        }),
        label="Quartier"
    )
    restauration_montant = forms.DecimalField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: 1000',
            'step': '0.01'
        }),
        label="Montant (FCFA)",
        min_value=0.01
    )
    restauration_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label="Date"
    )
    restauration_commentaire = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 'rows': 2,
            'placeholder': 'Observations (optionnel)'
        }),
        required=False,
        label="Commentaire"
    )
    restauration_photo = forms.ImageField(
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*'
        }),
        required=False,
        label="Photo"
    )
    
    # SERVICES
    services_description = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 'rows': 2,
            'placeholder': 'Ex: Coupe de cheveux'
        }),
        label="Description"
    )
    services_lieu = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: Salon de coiffure Excellence'
        }),
        label="Lieu/Établissement"
    )
    services_quartier = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: Bépanda'
        }),
        label="Quartier"
    )
    services_montant = forms.DecimalField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: 2000',
            'step': '0.01'
        }),
        label="Montant (FCFA)",
        min_value=0.01
    )
    services_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label="Date"
    )
    services_commentaire = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 'rows': 2,
            'placeholder': 'Observations (optionnel)'
        }),
        required=False,
        label="Commentaire"
    )
    services_photo = forms.ImageField(
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*'
        }),
        required=False,
        label="Photo"
    )
    
    def clean(self):
        cleaned_data = super().clean()
        # Valider que toutes les dates ne sont pas dans le futur
        today = timezone.now().date()
        for field in ['transport_date', 'logement_date', 'restauration_date', 'services_date']:
            date = cleaned_data.get(field)
            if date and date > today:
                self.add_error(field, "La date ne peut pas être dans le futur.")
        return cleaned_data