from django.shortcuts import render
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Count, Avg, Min, Max, Sum, Q
from django.utils import timezone
from .models import Enqueteur, Enquete, Repondant, Depense
from .forms import EnqueteurForm, EnqueteForm, RepondantForm, DepenseForm, QuatreDepensesForm
import json
from decimal import Decimal
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

# Create your views here.

def home(request):
    """Page d'accueil"""
    context = {
        'total_enqueteurs': Enqueteur.objects.count(),
        'total_enquetes': Enquete.objects.count(),
        'total_repondants': Repondant.objects.count(),
        'total_depenses': Depense.objects.count(),
    }
    return render(request, 'tracker/home.html', context)

def enqueteur_create(request):
    """Créer un nouvel enquêteur"""
    if request.method == 'POST':
        form = EnqueteurForm(request.POST)
        if form.is_valid():
            enqueteur = form.save()
            messages.success(request, f'Enquêteur {enqueteur.nom_complet} créé avec succès !')
            return redirect('enquete_create', enqueteur_id=enqueteur.id)
    else:
        form = EnqueteurForm()
    
    return render(request, 'tracker/enqueteur_form.html', {'form': form})

def enquete_create(request, enqueteur_id):
    """Créer une nouvelle enquête"""
    enqueteur = get_object_or_404(Enqueteur, id=enqueteur_id)
    
    if request.method == 'POST':
        form = EnqueteForm(request.POST)
        if form.is_valid():
            enquete = form.save(commit=False)
            enquete.enqueteur = enqueteur
            enquete.save()
            messages.success(request, 'Enquête créée avec succès !')
            return redirect('repondant_create', enquete_id=enquete.id)
    else:
        # Pré-remplir avec l'enquêteur et la date/heure actuelle
        form = EnqueteForm(initial={
            'enqueteur': enqueteur,
            'date_enquete': timezone.now().date(),
            'heure_debut': timezone.now().time()
        })
    
    return render(request, 'tracker/enquete_form.html', {
        'form': form,
        'enqueteur': enqueteur
    })

def repondant_create(request, enquete_id):
    """Créer un nouveau répondant"""
    enquete = get_object_or_404(Enquete, id=enquete_id)
    
    if request.method == 'POST':
        form = RepondantForm(request.POST)
        if form.is_valid():
            repondant = form.save(commit=False)
            repondant.enquete = enquete
            repondant.save()
            messages.success(request, f'Répondant ajouté avec succès !')
            return redirect('depenses_create', repondant_id=repondant.id)
    else:
        form = RepondantForm()
    
    return render(request, 'tracker/repondant_form.html', {
        'form': form,
        'enquete': enquete
    })

def depenses_create(request, repondant_id):
    """Créer les 4 dépenses pour un répondant"""
    repondant = get_object_or_404(Repondant, id=repondant_id)
    
    if request.method == 'POST':
        form = QuatreDepensesForm(request.POST, request.FILES)
        if form.is_valid():
            # Créer les 4 dépenses
            types_depenses = ['transport', 'logement', 'restauration', 'services']
            
            for type_dep in types_depenses:
                depense = Depense(
                    repondant=repondant,
                    type_depense=type_dep,
                    description=form.cleaned_data[f'{type_dep}_description'],
                    lieu_etablissement=form.cleaned_data[f'{type_dep}_lieu'],
                    quartier=form.cleaned_data[f'{type_dep}_quartier'],
                    montant=form.cleaned_data[f'{type_dep}_montant'],
                    date_depense=form.cleaned_data[f'{type_dep}_date'],
                    commentaire=form.cleaned_data.get(f'{type_dep}_commentaire', ''),
                    photo=form.cleaned_data.get(f'{type_dep}_photo', None)
                )
                depense.save()
            
            messages.success(request, f'Les 4 dépenses ont été enregistrées avec succès !')
            
            # Demander si l'enquêteur veut ajouter un autre répondant
            return redirect('enquete_continue', enquete_id=repondant.enquete.id)
    else:
        form = QuatreDepensesForm()
    
    return render(request, 'tracker/depense_form.html', {
        'form': form,
        'repondant': repondant
    })

def enquete_continue(request, enquete_id):
    """Page pour continuer ou terminer l'enquête"""
    enquete = get_object_or_404(Enquete, id=enquete_id)
    nombre_repondants = enquete.repondants.count()
    
    return render(request, 'tracker/enquete_continue.html', {
        'enquete': enquete,
        'nombre_repondants': nombre_repondants
    })

def liste_enquetes(request):
    """Liste de toutes les enquêtes approuvées"""
    # Afficher seulement les enquêtes approuvées
    enquetes = Enquete.objects.filter(statut='approuvee').select_related('enqueteur')
    
    enquetes_data = []
    for enquete in enquetes:
        enquetes_data.append({
            'enquete': enquete,
            'nb_repondants': enquete.repondants.count(),
            'nb_depenses': sum(r.depenses.count() for r in enquete.repondants.all())
        })
    
    return render(request, 'tracker/liste_enquetes.html', {
        'enquetes_data': enquetes_data
    })

def dashboard(request):
    """Dashboard avec statistiques et graphiques"""
    # Statistiques générales
    stats = {
        'total_depenses': Depense.objects.count(),
        'total_repondants': Repondant.objects.count(),
        'montant_total': Depense.objects.aggregate(Sum('montant'))['montant__sum'] or 0,
    }

    # Statistiques par type de dépense
    depenses_par_type = Depense.objects.values('type_depense').annotate(
        nombre=Count('id'),
        moyenne=Avg('montant'),
        min=Min('montant'),
        max=Max('montant')
    )

    # Statistiques par quartier
    depenses_par_quartier = Depense.objects.values('quartier').annotate(
            nombre=Count('id'),
    moyenne=Avg('montant')
).order_by('-nombre')[:10]
    
    # Préparer les données pour les graphiques Plotly
    # Graphique 1: Répartition par type de dépense
    types_labels = []
    types_values = []
    for item in depenses_par_type:
        types_labels.append(dict(Depense.TYPE_CHOICES)[item['type_depense']])
        types_values.append(float(item['moyenne']))
    
    # Graphique 2: Top 10 quartiers
    quartiers_labels = [item['quartier'] for item in depenses_par_quartier]
    quartiers_values = [float(item['moyenne']) for item in depenses_par_quartier]
    
    # Évolution temporelle
    depenses_temps = Depense.objects.values('date_depense').annotate(
        nombre=Count('id'),
        total=Sum('montant')
    ).order_by('date_depense')
    
    dates_labels = [str(item['date_depense']) for item in depenses_temps]
    dates_values = [float(item['total']) for item in depenses_temps]
    
    context = {
        'stats': stats,
        'depenses_par_type': depenses_par_type,
        'depenses_par_quartier': depenses_par_quartier,
        # Données pour graphiques
        'types_labels': json.dumps(types_labels),
        'types_values': json.dumps(types_values),
        'quartiers_labels': json.dumps(quartiers_labels),
        'quartiers_values': json.dumps(quartiers_values),
        'dates_labels': json.dumps(dates_labels),
        'dates_values': json.dumps(dates_values),
    }
    
    return render(request, 'tracker/dashboard.html', context)

def comparaison(request):
    """Page de comparaison entre quartiers"""
    quartiers = Depense.objects.values_list('quartier', flat=True).distinct()
    
    quartier1 = request.GET.get('quartier1')
    quartier2 = request.GET.get('quartier2')
    type_depense = request.GET.get('type_depense', 'all')
    
    context = {
        'quartiers': quartiers,
        'quartier1': quartier1,
        'quartier2': quartier2,
        'type_depense': type_depense,
        'types_depenses': Depense.TYPE_CHOICES,
    }
    
    if quartier1 and quartier2:
        filter_q1 = Q(quartier=quartier1)
        filter_q2 = Q(quartier=quartier2)
        
        if type_depense != 'all':
            filter_q1 &= Q(type_depense=type_depense)
            filter_q2 &= Q(type_depense=type_depense)
        
        depenses_q1 = Depense.objects.filter(filter_q1)
        depenses_q2 = Depense.objects.filter(filter_q2)
        
        stats_q1 = depenses_q1.aggregate(
            moyenne=Avg('montant'),
            min=Min('montant'),
            max=Max('montant'),
            total=Sum('montant'),
            nombre=Count('id')
        )
        
        stats_q2 = depenses_q2.aggregate(
            moyenne=Avg('montant'),
            min=Min('montant'),
            max=Max('montant'),
            total=Sum('montant'),
            nombre=Count('id')
        )
        
        types_q1 = depenses_q1.values('type_depense').annotate(moyenne=Avg('montant'))
        types_q2 = depenses_q2.values('type_depense').annotate(moyenne=Avg('montant'))
        
        types_labels = [dict(Depense.TYPE_CHOICES)[t] for t in ['transport', 'logement', 'restauration', 'services']]
        
        dict_q1 = {item['type_depense']: float(item['moyenne'] or 0) for item in types_q1}
        dict_q2 = {item['type_depense']: float(item['moyenne'] or 0) for item in types_q2}
        
        values_q1 = [dict_q1.get(t, 0) for t in ['transport', 'logement', 'restauration', 'services']]
        values_q2 = [dict_q2.get(t, 0) for t in ['transport', 'logement', 'restauration', 'services']]
        
        context.update({
            'stats_q1': stats_q1,
            'stats_q2': stats_q2,
            'types_labels': json.dumps(types_labels),
            'values_q1': json.dumps(values_q1),
            'values_q2': json.dumps(values_q2),
        })
    
    return render(request, 'tracker/comparaison.html', context)

def anomalies(request):
    """Détection et affichage des anomalies"""
    import statistics
    from collections import defaultdict
    from decimal import Decimal, InvalidOperation
    
    anomalies_detectees = []
    
    types_depenses = ['transport', 'logement', 'restauration', 'services']
    quartiers = Depense.objects.values_list('quartier', flat=True).distinct()
    
    for type_dep in types_depenses:
        for quartier in quartiers:
            depenses = Depense.objects.filter(type_depense=type_dep, quartier=quartier)
            
            if depenses.count() < 5:
                continue
            
            # Convertir en float de manière sécurisée
            montants = []
            depenses_valides = []
            for d in depenses:
                try:
                    # Utilisation de str() avant float() pour garantir la compatibilité Decimal/Float
                    montant_val = float(str(d.montant))
                    if montant_val > 0:
                        montants.append(montant_val)
                        depenses_valides.append(d)
                except (ValueError, TypeError, InvalidOperation):
                    continue
            
            if len(montants) < 5:
                continue
            
            try:
                q1 = statistics.quantiles(montants, n=4)[0]
                q3 = statistics.quantiles(montants, n=4)[2]
                iqr = q3 - q1
                limite_inf = q1 - 1.5 * iqr
                limite_sup = q3 + 1.5 * iqr
                
                for i, d in enumerate(depenses_valides):
                    try:
                        montant = montants[i]
                        if montant < limite_inf or montant > limite_sup:
                            anomalies_detectees.append({
                                'depense': d,
                                'type': dict(Depense.TYPE_CHOICES)[type_dep],
                                'quartier': quartier,
                                'montant': montant,
                                'limite_inf': round(limite_inf, 2),
                                'limite_sup': round(limite_sup, 2),
                                'raison': f"Montant hors de l'intervalle [{round(limite_inf, 2)}, {round(limite_sup, 2)}]"
                            })
                    except Exception:
                        continue
            except Exception:
                continue
    
    # Détecter les doublons - VERSION SÉCURISÉE
    doublons_dict = defaultdict(list)
    
    # Utiliser values() pour éviter de charger les objets complets
    try:
        depenses_data = Depense.objects.values('id', 'repondant_id', 'type_depense', 'montant', 'date_depense')
        
        for dep_data in depenses_data:
            try:
                # Convertir le montant en string pour éviter les erreurs decimal
                montant_str = str(dep_data['montant'])
                key = (
                    dep_data['repondant_id'],
                    dep_data['type_depense'],
                    montant_str,
                    str(dep_data['date_depense'])
                )
                
                # Récupérer l'objet Depense seulement si nécessaire
                dep_obj = Depense.objects.get(id=dep_data['id'])
                doublons_dict[key].append(dep_obj)
            except Exception:
                continue
    except Exception:
        pass
    
    doublons = [depenses for depenses in doublons_dict.values() if len(depenses) > 1]
    
    # Anomalies enregistrées
    try:
        anomalies_enregistrees = Anomalie.objects.all().select_related('depense')
    except Exception:
        anomalies_enregistrees = []
    
    context = {
        'anomalies_detectees': anomalies_detectees[:50],
        'doublons': doublons[:20],
        'anomalies_enregistrees': anomalies_enregistrees,
        'total_anomalies': len(anomalies_detectees),
        'total_doublons': len(doublons),
    }
    
    return render(request, 'tracker/anomalies.html', context)

def marquer_anomalie(request, depense_id):
    """Marquer ou démarquer une dépense comme anomalie"""
    depense = get_object_or_404(Depense, id=depense_id)
    
    if request.method == 'POST':
        depense.est_anomalie = not depense.est_anomalie
        if depense.est_anomalie:
            depense.explication_anomalie = request.POST.get('explication', '')
        else:
            depense.explication_anomalie = None
        depense.save()
        
        action = "marquée" if depense.est_anomalie else "démarquée"
        messages.success(request, f'Dépense {action} comme anomalie.')
    
    return redirect('anomalies')

def invalider_depense(request, depense_id):
    """Invalider une dépense"""
    depense = get_object_or_404(Depense, id=depense_id)
    depense.est_valide = False
    depense.save()
    messages.warning(request, 'Dépense invalidée.')
    return redirect('anomalies')

@staff_member_required
def liste_validation(request):
    """Liste des enquêtes en attente de validation"""
    enquetes_en_attente = Enquete.objects.filter(statut='en_attente').select_related('enqueteur')
    enquetes_approuvees = Enquete.objects.filter(statut='approuvee').select_related('enqueteur')
    enquetes_rejetees = Enquete.objects.filter(statut='rejetee').select_related('enqueteur')
    
    enquetes_en_attente_data = []
    for enquete in enquetes_en_attente:
        enquetes_en_attente_data.append({
            'enquete': enquete,
            'nb_repondants': enquete.repondants.count(),
            'nb_depenses': sum(r.depenses.count() for r in enquete.repondants.all())
        })
    
    context = {
        'enquetes_en_attente': enquetes_en_attente_data,
        'enquetes_approuvees': enquetes_approuvees,
        'enquetes_rejetees': enquetes_rejetees,
    }
    
    return render(request, 'tracker/validation.html', context)

@staff_member_required
def approuver_enquete(request, enquete_id):
    """Approuver une enquête"""
    enquete = get_object_or_404(Enquete, id=enquete_id)
    
    if request.method == 'POST':
        try:
            enquete.statut = 'approuvee'
            enquete.date_validation = timezone.now()
            enquete.validee_par = request.user.username if request.user.is_authenticated else 'Anonyme'
            enquete.save()
            
            messages.success(request, f'Enquête approuvée avec succès !')
        except Exception as e:
            messages.error(request, f'Erreur lors de l\'approbation : {str(e)}')
        
        return redirect('liste_validation')
    
    return redirect('liste_validation')

@staff_member_required
def rejeter_enquete(request, enquete_id):
    """Rejeter une enquête"""
    enquete = get_object_or_404(Enquete, id=enquete_id)
    
    if request.method == 'POST':
        try:
            motif = request.POST.get('motif', 'Non spécifié')
            enquete.statut = 'rejetee'
            enquete.motif_rejet = motif
            enquete.date_validation = timezone.now()
            enquete.validee_par = request.user.username if request.user.is_authenticated else 'Anonyme'
            enquete.save()
            
            messages.warning(request, f'Enquête rejetée avec succès.')
        except Exception as e:
            messages.error(request, f'Erreur lors du rejet : {str(e)}')
        
        return redirect('liste_validation')
    
    # Si ce n'est pas une requête POST, rediriger
    return redirect('liste_validation')

@staff_member_required
def detail_enquete(request, enquete_id):
    """Détail d'une enquête pour validation"""
    try:
        enquete = get_object_or_404(Enquete, id=enquete_id)
        repondants = enquete.repondants.all()
        
        repondants_data = []
        for repondant in repondants:
            try:
                # Récupérer les dépenses de manière sécurisée
                depenses_list = []
                depenses_values = repondant.depenses.values(
                    'id', 'type_depense', 'description', 
                    'quartier', 'montant', 'date_depense'
                )
                
                for dep_val in depenses_values:
                    try:
                        # Créer un objet simplifié avec montant converti
                        dep_safe = {
                            'id': dep_val['id'],
                            'type_depense': dep_val['type_depense'],
                            'type_depense_display': dict(Depense.TYPE_CHOICES).get(dep_val['type_depense']),
                            'description': dep_val['description'],
                            'quartier': dep_val['quartier'],
                            'montant': float(str(dep_val['montant'])),
                            'date_depense': dep_val['date_depense'],
                        }
                        depenses_list.append(dep_safe)
                    except Exception as e:
                        # Ajouter une dépense avec valeur par défaut si erreur
                        depenses_list.append({
                            'id': dep_val.get('id', 0),
                            'type_depense': dep_val.get('type_depense', 'inconnu'),
                            'type_depense_display': 'Inconnu',
                            'description': 'Erreur de chargement',
                            'quartier': 'N/A',
                            'montant': 0,
                            'date_depense': None,
                        })
                        continue
                
                repondants_data.append({
                    'repondant': repondant,
                    'depenses': depenses_list
                })
            except Exception:
                continue
        
        context = {
            'enquete': enquete,
            'repondants_data': repondants_data,
        }
        
        return render(request, 'tracker/detail_enquete.html', context)
    
    except Exception as e:
        messages.error(request, f'Erreur lors du chargement des détails : {str(e)}')
        return redirect('liste_validation')

def export_excel_toutes_depenses(request):
    """Exporter toutes les dépenses en Excel"""
    # Créer un workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Toutes les dépenses"
    
    # Style des en-têtes
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    # En-têtes
    headers = [
        'ID', 'Date Enquête', 'Enquêteur', 'Matricule', 'Répondant', 
        'Statut Répondant', 'Âge', 'Sexe', 'Quartier Résidence',
        'Type Dépense', 'Description', 'Lieu/Établissement', 
        'Quartier Dépense', 'Montant (FCFA)', 'Date Dépense', 'Commentaire'
    ]
    
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    # Récupérer les dépenses des enquêtes approuvées
    depenses = Depense.objects.filter(
        repondant__enquete__statut='approuvee'
    ).select_related(
        'repondant__enquete__enqueteur',
        'repondant'
    ).order_by('-date_depense')
    
    # Remplir les données
    row_num = 2
    for depense in depenses:
        try:
            ws.cell(row=row_num, column=1).value = depense.id
            ws.cell(row=row_num, column=2).value = depense.repondant.enquete.date_enquete.strftime('%d/%m/%Y')
            ws.cell(row=row_num, column=3).value = depense.repondant.enquete.enqueteur.nom_complet
            ws.cell(row=row_num, column=4).value = depense.repondant.enquete.enqueteur.matricule
            ws.cell(row=row_num, column=5).value = depense.repondant.nom or f"Anonyme-{depense.repondant.id}"
            ws.cell(row=row_num, column=6).value = depense.repondant.get_statut_display()
            ws.cell(row=row_num, column=7).value = depense.repondant.age
            ws.cell(row=row_num, column=8).value = depense.repondant.get_sexe_display()
            ws.cell(row=row_num, column=9).value = depense.repondant.quartier_residence
            ws.cell(row=row_num, column=10).value = depense.get_type_depense_display()
            ws.cell(row=row_num, column=11).value = depense.description
            ws.cell(row=row_num, column=12).value = depense.lieu_etablissement
            ws.cell(row=row_num, column=13).value = depense.quartier
            ws.cell(row=row_num, column=14).value = float(depense.montant)
            ws.cell(row=row_num, column=15).value = depense.date_depense.strftime('%d/%m/%Y')
            ws.cell(row=row_num, column=16).value = depense.commentaire or ""
            row_num += 1
        except Exception:
            continue
    
    # Ajuster la largeur des colonnes
    for col_num in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col_num)].width = 15
    
    # Préparer la réponse HTTP
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=ecotrack_toutes_depenses.xlsx'
    
    wb.save(response)
    return response

def export_excel_par_enquete(request, enquete_id):
    """Exporter une enquête spécifique en Excel"""
    enquete = get_object_or_404(Enquete, id=enquete_id)
    
    # Créer un workbook
    wb = Workbook()
    ws = wb.active
    ws.title = f"Enquête {enquete.date_enquete}"
    
    # Style des en-têtes
    header_fill = PatternFill(start_color="70AD47", end_color="70AD47", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    # Informations de l'enquête
    ws['A1'] = "ENQUÊTE - ECOTRACK LOCAL"
    ws['A1'].font = Font(bold=True, size=16)
    ws.merge_cells('A1:F1')
    
    ws['A2'] = f"Date: {enquete.date_enquete.strftime('%d/%m/%Y')}"
    ws['A3'] = f"Enquêteur: {enquete.enqueteur.nom_complet} ({enquete.enqueteur.matricule})"
    ws['A4'] = f"Statut: {enquete.get_statut_display()}"
    
    # En-têtes des données
    headers = [
        'Répondant', 'Âge', 'Sexe', 'Type Dépense', 
        'Description', 'Quartier', 'Montant (FCFA)', 'Date'
    ]
    
    row_start = 6
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row_start, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    # Remplir les données
    row_num = row_start + 1
    for repondant in enquete.repondants.all():
        for depense in repondant.depenses.all():
            try:
                ws.cell(row=row_num, column=1).value = repondant.nom or f"Anonyme-{repondant.id}"
                ws.cell(row=row_num, column=2).value = repondant.age
                ws.cell(row=row_num, column=3).value = repondant.get_sexe_display()
                ws.cell(row=row_num, column=4).value = depense.get_type_depense_display()
                ws.cell(row=row_num, column=5).value = depense.description[:50]
                ws.cell(row=row_num, column=6).value = depense.quartier
                ws.cell(row=row_num, column=7).value = float(depense.montant)
                ws.cell(row=row_num, column=8).value = depense.date_depense.strftime('%d/%m/%Y')
                row_num += 1
            except Exception:
                continue
    
    # Ajuster la largeur des colonnes
    for col_num in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col_num)].width = 15
    
    # Préparer la réponse HTTP
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename=ecotrack_enquete_{enquete.id}.xlsx'
    
    wb.save(response)
    return response

def export_excel_synthese(request):
    """Exporter une synthèse statistique en Excel"""
    wb = Workbook()
    
    # Feuille 1: Statistiques par type
    ws1 = wb.active
    ws1.title = "Par Type"
    
    ws1['A1'] = "SYNTHÈSE PAR TYPE DE DÉPENSE"
    ws1['A1'].font = Font(bold=True, size=14)
    ws1.merge_cells('A1:F1')
    
    headers = ['Type', 'Nombre', 'Moyenne (FCFA)', 'Min (FCFA)', 'Max (FCFA)', 'Total (FCFA)']
    for col_num, header in enumerate(headers, 1):
        ws1.cell(row=3, column=col_num).value = header
        ws1.cell(row=3, column=col_num).font = Font(bold=True)
    
    from django.db.models import Count, Avg, Min, Max, Sum
    stats_type = Depense.objects.filter(
        repondant__enquete__statut='approuvee'
    ).values('type_depense').annotate(
        nombre=Count('id'),
        moyenne=Avg('montant'),
        min=Min('montant'),
        max=Max('montant'),
        total=Sum('montant')
    )
    
    row = 4
    for stat in stats_type:
        ws1.cell(row=row, column=1).value = dict(Depense.TYPE_CHOICES)[stat['type_depense']]
        ws1.cell(row=row, column=2).value = stat['nombre']
        ws1.cell(row=row, column=3).value = float(stat['moyenne'] or 0)
        ws1.cell(row=row, column=4).value = float(stat['min'] or 0)
        ws1.cell(row=row, column=5).value = float(stat['max'] or 0)
        ws1.cell(row=row, column=6).value = float(stat['total'] or 0)
        row += 1
    
    # Feuille 2: Statistiques par quartier
    ws2 = wb.create_sheet("Par Quartier")
    
    ws2['A1'] = "SYNTHÈSE PAR QUARTIER"
    ws2['A1'].font = Font(bold=True, size=14)
    ws2.merge_cells('A1:D1')
    
    headers2 = ['Quartier', 'Nombre', 'Moyenne (FCFA)', 'Total (FCFA)']
    for col_num, header in enumerate(headers2, 1):
        ws2.cell(row=3, column=col_num).value = header
        ws2.cell(row=3, column=col_num).font = Font(bold=True)
    
    stats_quartier = Depense.objects.filter(
        repondant__enquete__statut='approuvee'
    ).values('quartier').annotate(
        nombre=Count('id'),
        moyenne=Avg('montant'),
        total=Sum('montant')
    ).order_by('-nombre')[:20]
    
    row = 4
    for stat in stats_quartier:
        ws2.cell(row=row, column=1).value = stat['quartier']
        ws2.cell(row=row, column=2).value = stat['nombre']
        ws2.cell(row=row, column=3).value = float(stat['moyenne'] or 0)
        ws2.cell(row=row, column=4).value = float(stat['total'] or 0)
        row += 1
    
    # Ajuster largeurs
    for ws in [ws1, ws2]:
        for col_num in range(1, 7):
            ws.column_dimensions[get_column_letter(col_num)].width = 18
    
    # Préparer la réponse HTTP
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=ecotrack_synthese.xlsx'
    
    wb.save(response)
    return response