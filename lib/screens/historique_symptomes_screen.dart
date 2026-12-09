import 'package:flutter/material.dart';
import 'package:mon_cycle/data/catalogues.dart';
import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/models/regles.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/utils/dates.dart';
import 'package:mon_cycle/widgets/entete_retour.dart';

const _periodes = ['Cette semaine', 'Ce mois-ci', '3 derniers mois', 'Tout'];
const _tous = 'Tous les symptômes';

/// Profil > Historique des symptômes.
class HistoriqueSymptomesScreen extends StatefulWidget {
  const HistoriqueSymptomesScreen({super.key});

  @override
  State<HistoriqueSymptomesScreen> createState() =>
      _HistoriqueSymptomesScreenState();
}

class _HistoriqueSymptomesScreenState extends State<HistoriqueSymptomesScreen> {
  String _periode = 'Cette semaine';
  String _symptome = _tous;

  DateTime? _debutPeriode(DateTime auj) {
    switch (_periode) {
      case 'Cette semaine':
        return ajouterJours(auj, -(auj.weekday - 1));
      case 'Ce mois-ci':
        return DateTime(auj.year, auj.month, 1);
      case '3 derniers mois':
        return ajouterJours(auj, -90);
      default:
        return null;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: ListenableBuilder(
          listenable: CycleStore.instance,
          builder: (context, _) {
            final auj = dateSeule(DateTime.now());
            final debut = _debutPeriode(auj);
            final visibles = CycleStore.instance.saisies.where((e) {
              final dansPeriode = debut == null || !e.key.isBefore(debut);
              final bonSymptome =
                  _symptome == _tous || e.value.symptomes.contains(_symptome);
              return dansPeriode && bonSymptome;
            }).toList();

            return ListView(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
              children: [
                const EnteteRetour('Historique des symptômes', retourVers: '/profil'),
                const Padding(
                  padding: EdgeInsets.only(left: 16, bottom: 14),
                  child: Text(
                    'Consulter les saisies quotidiennes',
                    style: TextStyle(fontSize: 13, color: AppColors.muted),
                  ),
                ),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: const Color(0xFFF3EAFA),
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: const Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Historique des symptômes et humeurs',
                        style: TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.w700,
                          color: AppColors.text,
                        ),
                      ),
                      SizedBox(height: 4),
                      Text(
                        'Filtre les entrées par date.',
                        style: TextStyle(fontSize: 12.5, color: AppColors.muted),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 14),
                Row(
                  children: [
                    Expanded(
                      child: _Filtre(
                        valeur: _periode,
                        options: _periodes,
                        onChanged: (v) => setState(() => _periode = v),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: _Filtre(
                        valeur: _symptome,
                        options: [
                          _tous,
                          ...symptomesCommuns,
                          ...symptomesSopk,
                        ],
                        onChanged: (v) => setState(() => _symptome = v),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                if (visibles.isEmpty)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 24),
                    child: Center(
                      child: Text(
                        'Aucune saisie sur cette période.',
                        style: TextStyle(color: AppColors.muted),
                      ),
                    ),
                  )
                else
                  for (final e in visibles)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: _CarteSaisie(date: e.key, entree: e.value),
                    ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _Filtre extends StatelessWidget {
  final String valeur;
  final List<String> options;
  final ValueChanged<String> onChanged;
  const _Filtre({
    required this.valeur,
    required this.options,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 50,
      padding: const EdgeInsets.symmetric(horizontal: 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppColors.line),
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          value: valeur,
          isExpanded: true,
          icon: const Icon(Icons.keyboard_arrow_down, color: AppColors.muted),
          style: const TextStyle(fontSize: 13.5, color: AppColors.text),
          dropdownColor: Colors.white,
          items: [
            for (final o in options)
              DropdownMenuItem(
                value: o,
                child: Text(o, overflow: TextOverflow.ellipsis),
              ),
          ],
          onChanged: (v) {
            if (v != null) onChanged(v);
          },
        ),
      ),
    );
  }
}

class _CarteSaisie extends StatelessWidget {
  final DateTime date;
  final EntreeJour entree;
  const _CarteSaisie({required this.date, required this.entree});

  @override
  Widget build(BuildContext context) {
    final symptomes = entree.symptomes.map(nomLong).join(' • ');
    final humeurs = entree.humeurs.map((h) => h.toLowerCase()).join(', ');
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.line),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            dateComplete(date),
            style: const TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w700,
              color: AppColors.text,
            ),
          ),
          if (symptomes.isNotEmpty) ...[
            const SizedBox(height: 10),
            Text(symptomes, style: const TextStyle(fontSize: 13, color: AppColors.text)),
          ],
          if (humeurs.isNotEmpty) ...[
            const SizedBox(height: 6),
            Text(
              'Humeur : $humeurs',
              style: const TextStyle(fontSize: 12.5, color: AppColors.muted),
            ),
          ],
          if (entree.commentaire.isNotEmpty) ...[
            const SizedBox(height: 6),
            Text(
              entree.commentaire,
              style: const TextStyle(fontSize: 12.5, color: AppColors.muted),
            ),
          ],
        ],
      ),
    );
  }
}
