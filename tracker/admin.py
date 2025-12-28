from django.contrib import admin
from .models import Enqueteur, Enquete, Repondant, Depense, Anomalie

# Register your models here.

@admin.register(Enqueteur)
class EnqueteurAdmin(admin.ModelAdmin):
    list_display = ['nom_complet', 'matricule', 'telephone', 'email', 'institution', 'date_creation']
    search_fields = ['nom_complet', 'matricule', 'email']
    list_filter = ['institution', 'date_creation']

@admin.register(Enquete)
class EnqueteAdmin(admin.ModelAdmin):
    list_display = ['enqueteur', 'date_enquete', 'heure_debut', 'date_creation']
    list_filter = ['date_enquete', 'enqueteur']
    search_fields = ['enqueteur__nom_complet']
    date_hierarchy = 'date_enquete'

@admin.register(Repondant)
class RepondantAdmin(admin.ModelAdmin):
    list_display = ['nom', 'statut', 'age', 'sexe', 'quartier_residence', 'enquete', 'date_creation']
    list_filter = ['statut', 'sexe', 'quartier_residence', 'date_creation']
    search_fields = ['nom', 'quartier_residence', 'etablissement']

@admin.register(Depense)
class DepenseAdmin(admin.ModelAdmin):
    list_display = ['type_depense', 'montant', 'quartier', 'date_depense', 'repondant', 'a_anomalie']
    list_filter = ['type_depense', 'quartier', 'date_depense']
    search_fields = ['description', 'lieu_etablissement', 'quartier']
    date_hierarchy = 'date_depense'
    readonly_fields = ['date_creation', 'date_modification']
    actions = ['marquer_comme_anomalie']
    
    fieldsets = (
        ('Informations générales', {
            'fields': ('repondant', 'type_depense', 'description')
        }),
        ('Localisation', {
            'fields': ('lieu_etablissement', 'quartier')
        }),
        ('Montant et date', {
            'fields': ('montant', 'date_depense')
        }),
        ('Détails supplémentaires', {
            'fields': ('commentaire', 'photo')
        }),
        ('Métadonnées', {
            'fields': ('date_creation', 'date_modification'),
            'classes': ('collapse',)
        }),
    )
    
    def a_anomalie(self, obj):
        """Indique si la dépense a une anomalie associée"""
        if obj.anomalies.exists():
            return "🚨 Oui"
        return "✅ Non"
    a_anomalie.short_description = "Anomalie ?"
    
    def marquer_comme_anomalie(self, request, queryset):
        """Action pour marquer les dépenses sélectionnées comme anomalies"""
        from tracker.models import Anomalie
        from django.utils import timezone
        
        count = 0
        for depense in queryset:
            # Vérifier si pas déjà marquée
            if not depense.anomalies.filter(type_anomalie='manuel').exists():
                Anomalie.objects.create(
                    depense=depense,
                    type_anomalie='manuel',
                    description=f"Marquée manuellement depuis l'admin",
                    detectee_par=request.user.username,
                    statut='detectee'
                )
                count += 1
        
        self.message_user(request, f"{count} dépense(s) marquée(s) comme anomalie.")
    
    marquer_comme_anomalie.short_description = "🚨 Marquer comme anomalie"

@admin.register(Anomalie)
class AnomalieAdmin(admin.ModelAdmin):
    list_display = ['depense_info', 'type_anomalie', 'statut', 'detectee_par', 'date_detection']
    list_filter = ['type_anomalie', 'statut', 'date_detection']
    search_fields = ['description', 'explication']
    date_hierarchy = 'date_detection'
    readonly_fields = ['date_detection', 'depense', 'type_anomalie', 'description', 'detectee_par']
    
    # Désactiver l'ajout manuel
    def has_add_permission(self, request):
        return False
    
    # Permettre seulement la consultation et modification du statut
    def get_readonly_fields(self, request, obj=None):
        if obj:  # En mode édition
            return ['date_detection', 'depense', 'type_anomalie', 'description', 'detectee_par']
        return self.readonly_fields
    
    fieldsets = (
        ('Informations de l\'anomalie', {
            'fields': ('depense', 'type_anomalie', 'description', 'detectee_par', 'date_detection')
        }),
        ('Traitement', {
            'fields': ('statut', 'explication', 'date_traitement')
        }),
    )
    
    def depense_info(self, obj):
        try:
            return f"{obj.depense.get_type_depense_display()} - {obj.depense.quartier} - {obj.depense.montant} FCFA"
        except:
            return "N/A"
    depense_info.short_description = "Dépense concernée"