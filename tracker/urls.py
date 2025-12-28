from django.urls import path
from . import views

urlpatterns = [
    # Page d'accueil
    path('', views.home, name='home'),
    
    # Formulaires de collecte
    path('enqueteur/nouveau/', views.enqueteur_create, name='enqueteur_create'),
    path('enquete/nouvelle/<int:enqueteur_id>/', views.enquete_create, name='enquete_create'),
    path('repondant/nouveau/<int:enquete_id>/', views.repondant_create, name='repondant_create'),
    path('depenses/nouvelles/<int:repondant_id>/', views.depenses_create, name='depenses_create'),
    path('enquete/continuer/<int:enquete_id>/', views.enquete_continue, name='enquete_continue'),
    
    # Liste et consultation
    path('enquetes/', views.liste_enquetes, name='liste_enquetes'),
    
    # Visualisation
    path('dashboard/', views.dashboard, name='dashboard'),
    path('comparaison/', views.comparaison, name='comparaison'),
    path('anomalies/', views.anomalies, name='anomalies'),
    
    # Actions
    path('anomalie/marquer/<int:depense_id>/', views.marquer_anomalie, name='marquer_anomalie'),
    path('depense/invalider/<int:depense_id>/', views.invalider_depense, name='invalider_depense'),

    # Validation des enquêtes
    path('validation/', views.liste_validation, name='liste_validation'),
    path('validation/approuver/<int:enquete_id>/', views.approuver_enquete, name='approuver_enquete'),
    path('validation/rejeter/<int:enquete_id>/', views.rejeter_enquete, name='rejeter_enquete'),
    path('validation/detail/<int:enquete_id>/', views.detail_enquete, name='detail_enquete'),

    # Export Excel
    path('export/toutes-depenses/', views.export_excel_toutes_depenses, name='export_toutes_depenses'),
    path('export/enquete/<int:enquete_id>/', views.export_excel_par_enquete, name='export_enquete'),
    path('export/synthese/', views.export_excel_synthese, name='export_synthese'),
]