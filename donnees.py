import os
import django
from datetime import date, timedelta
import random

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecotrack_project.settings')
django.setup()

from tracker.models import Enqueteur, Enquete, Repondant, Depense

# Créer 3 enquêteurs
enqueteurs_data = [
    {
        'nom_complet': 'NKOMO Jean Paul',
        'matricule': 'ENQ-001',
        'telephone': '237690123456',
        'email': 'nkomo@issea.cm',
        'institution': 'ISSEA'
    },
    {
        'nom_complet': 'MBALLA Marie Claire',
        'matricule': 'ENQ-002',
        'telephone': '237677234567',
        'email': 'mballa@issea.cm',
        'institution': 'ISSEA'
    },
    {
        'nom_complet': 'ATANGANA Pierre',
        'matricule': 'ENQ-003',
        'telephone': '237698345678',
        'email': 'atangana@issea.cm',
        'institution': 'ISSEA'
    }
]

enqueteurs = []
for data in enqueteurs_data:
    enq, created = Enqueteur.objects.get_or_create(
        matricule=data['matricule'],
        defaults=data
    )
    enqueteurs.append(enq)
    if created:
        print(f"✅ Enquêteur créé : {enq.nom_complet}")

# Quartiers
quartiers = ['Melen', 'Biyem-Assi', 'Omnisport']

# Données réalistes par quartier
donnees_par_quartier = {
    'Melen': {
        'transport': (150, 500),
        'logement': (25000, 45000),
        'restauration': (800, 2000),
        'services': (1500, 5000)
    },
    'Biyem-Assi': {
        'transport': (200, 600),
        'logement': (30000, 50000),
        'restauration': (1000, 2500),
        'services': (2000, 6000)
    },
    'Omnisport': {
        'transport': (250, 700),
        'logement': (35000, 60000),
        'restauration': (1200, 3000),
        'services': (2500, 7000)
    }
}

prenoms_hommes = ['Alain', 'Bernard', 'Claude', 'Daniel', 'Eric', 'François', 'Georges', 'Henri']
prenoms_femmes = ['Alice', 'Beatrice', 'Christine', 'Diane', 'Emmanuelle', 'Florence', 'Gisèle', 'Hélène']
noms = ['NKOMO', 'MBALLA', 'ATANGANA', 'FOUDA', 'EBOGO', 'MANGA', 'OWONA', 'TCHOUA']

statuts = ['etudiant', 'travailleur', 'etudiant', 'etudiant', 'travailleur']
etablissements = ['Université de Yaoundé I', 'ISSEA', 'École Normale Supérieure', 'Université Catholique', 'IUT']

lieux_transport = {
    'Melen': ['Carrefour Melen', 'Arrêt Melen Centre', 'Station Melen'],
    'Biyem-Assi': ['Carrefour Biyem-Assi', 'Station Total Biyem', 'Arrêt Etoudi'],
    'Omnisport': ['Stade Omnisport', 'Carrefour Omnisport', 'Station Shell Omnisport']
}

lieux_logement = {
    'Melen': ['Résidence Les Palmiers', 'Cité Universitaire Melen', 'Chez l\'habitant Melen'],
    'Biyem-Assi': ['Résidence Etoudi', 'Logement étudiant Biyem', 'Studio Biyem Centre'],
    'Omnisport': ['Résidence Omnisport', 'Cité Omnisport', 'Appartement Omnisport']
}

lieux_restauration = {
    'Melen': ['Restaurant Chez Tantine', 'Maquis Le Campement', 'Cafétéria Campus'],
    'Biyem-Assi': ['Restaurant Etoudi', 'Maquis Biyem', 'Cantine Populaire'],
    'Omnisport': ['Restaurant Omnisport', 'Maquis du Stade', 'Cafétéria Express']
}

lieux_services = {
    'Melen': ['Salon Excellence Melen', 'Cybercafé Campus', 'Pharmacie du Campus'],
    'Biyem-Assi': ['Coiffure Moderne Biyem', 'Cyber Point', 'Pharmacie Etoudi'],
    'Omnisport': ['Salon VIP Omnisport', 'Pressing Omnisport', 'Centre de Santé']
}

print("\n🚀 Génération de 45 enregistrements (15 par quartier)...\n")

compteur = 0
date_base = date(2024, 12, 1)

for idx_quartier, quartier in enumerate(quartiers):
    print(f"\n📍 QUARTIER : {quartier}")
    print("=" * 50)
    
    enqueteur = enqueteurs[idx_quartier]
    
    # Créer une enquête pour ce quartier
    enquete = Enquete.objects.create(
        enqueteur=enqueteur,
        date_enquete=date_base + timedelta(days=idx_quartier),
        heure_debut='08:00',
        statut='approuvee'
    )
    print(f"✅ Enquête créée : {enquete}")
    
    # 15 répondants par quartier
    for i in range(15):
        compteur += 1
        
        # Profil du répondant
        sexe = random.choice(['M', 'F'])
        prenom = random.choice(prenoms_hommes if sexe == 'M' else prenoms_femmes)
        nom = random.choice(noms)
        age = random.randint(18, 30)
        statut = random.choice(statuts)
        
        repondant = Repondant.objects.create(
            enquete=enquete,
            nom=f"{prenom} {nom}",
            statut=statut,
            etablissement=random.choice(etablissements) if statut == 'etudiant' else None,
            age=age,
            sexe=sexe,
            quartier_residence=quartier,
            telephone=f"237{random.randint(690000000, 699999999)}"
        )
        
        print(f"  {compteur}. {repondant.nom} ({age} ans, {repondant.get_sexe_display()})")
        
        # TRANSPORT
        min_t, max_t = donnees_par_quartier[quartier]['transport']
        montant_transport = random.randint(min_t, max_t)
        Depense.objects.create(
            repondant=repondant,
            type_depense='transport',
            description=f"Course moto-taxi dans {quartier}",
            lieu_etablissement=random.choice(lieux_transport[quartier]),
            quartier=quartier,
            montant=montant_transport,
            date_depense=date_base + timedelta(days=idx_quartier + random.randint(0, 5)),
            commentaire=random.choice([
                "Trajet domicile-université",
                "Prix négocié",
                "Heure de pointe",
                "Trajet simple",
                ""
            ])
        )
        
        # LOGEMENT
        min_l, max_l = donnees_par_quartier[quartier]['logement']
        montant_logement = random.randint(min_l, max_l)
        Depense.objects.create(
            repondant=repondant,
            type_depense='logement',
            description=f"Loyer mensuel - {'Studio' if montant_logement > 40000 else 'Chambre'}",
            lieu_etablissement=random.choice(lieux_logement[quartier]),
            quartier=quartier,
            montant=montant_logement,
            date_depense=date_base + timedelta(days=idx_quartier),
            commentaire=random.choice([
                "Charges incluses",
                "Eau et électricité non comprises",
                "Logement meublé",
                "Caution versée",
                ""
            ])
        )
        
        # RESTAURATION
        min_r, max_r = donnees_par_quartier[quartier]['restauration']
        montant_resto = random.randint(min_r, max_r)
        Depense.objects.create(
            repondant=repondant,
            type_depense='restauration',
            description=random.choice([
                "Repas du midi - Riz sauce tomate",
                "Ndolé avec bâton de manioc",
                "Poulet DG",
                "Poisson braisé avec plantain",
                "Menu étudiant complet"
            ]),
            lieu_etablissement=random.choice(lieux_restauration[quartier]),
            quartier=quartier,
            montant=montant_resto,
            date_depense=date_base + timedelta(days=idx_quartier + random.randint(0, 5)),
            commentaire=random.choice([
                "Repas copieux",
                "Bonne qualité",
                "Service rapide",
                "Prix raisonnable",
                ""
            ])
        )
        
        # SERVICES
        min_s, max_s = donnees_par_quartier[quartier]['services']
        montant_service = random.randint(min_s, max_s)
        type_service = random.choice([
            "Coupe de cheveux",
            "Connexion internet mensuelle",
            "Recharge téléphone",
            "Pressing (3 pièces)",
            "Consultation médicale"
        ])
        Depense.objects.create(
            repondant=repondant,
            type_depense='services',
            description=type_service,
            lieu_etablissement=random.choice(lieux_services[quartier]),
            quartier=quartier,
            montant=montant_service,
            date_depense=date_base + timedelta(days=idx_quartier + random.randint(0, 5)),
            commentaire=random.choice([
                "Service de qualité",
                "Rapide et efficace",
                "Prix négocié",
                "Satisfait du résultat",
                ""
            ])
        )

print("\n" + "=" * 50)
print(f"✅ GÉNÉRATION TERMINÉE !")
print(f"📊 Total : {compteur} répondants = {compteur * 4} dépenses")
print(f"📍 Melen : 15 répondants")
print(f"📍 Biyem-Assi : 15 répondants")
print(f"📍 Omnisport : 15 répondants")
print("=" * 50)