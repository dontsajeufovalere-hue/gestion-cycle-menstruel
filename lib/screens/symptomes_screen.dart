import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/data/catalogues.dart';
import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/data/profil_store.dart';
import 'package:mon_cycle/models/regles.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/utils/dates.dart';
import 'package:mon_cycle/widgets/auth_page.dart';
import 'package:mon_cycle/widgets/entete_retour.dart';
import 'package:mon_cycle/widgets/pastille_choix.dart';
import 'package:mon_cycle/widgets/selecteur_segments.dart';

const _intensites = ['Faible', 'Modérée', 'Forte'];
const _douleurs = 'Douleurs abdo.';

class SymptomesScreen extends StatefulWidget {
  final DateTime? date; // null = aujourd'hui
  const SymptomesScreen({super.key, this.date});

  @override
  State<SymptomesScreen> createState() => _SymptomesScreenState();
}

class _SymptomesScreenState extends State<SymptomesScreen> {
  late final DateTime _date;
  final Set<String> _symptomes = {};
  final Set<String> _humeurs = {};
  String _intensite = 'Modérée';
  final _commentaire = TextEditingController();

  @override
  void initState() {
    super.initState();
    _date = dateSeule(widget.date ?? DateTime.now());
    final existante = CycleStore.instance.entree(_date);
    if (existante != null) {
      _symptomes.addAll(existante.symptomes);
      _humeurs.addAll(existante.humeurs);
      _intensite = existante.intensiteDouleurs ?? 'Modérée';
      _commentaire.text = existante.commentaire;
    }
  }

  @override
  void dispose() {
    _commentaire.dispose();
    super.dispose();
  }

  void _basculer(Set<String> ensemble, String valeur) => setState(() {
        if (!ensemble.remove(valeur)) ensemble.add(valeur);
      });

  Future<void> _enregistrer() async {
    final messenger = ScaffoldMessenger.of(context);
    await CycleStore.instance.enregistrerJour(
      _date,
      EntreeJour(
        symptomes: {..._symptomes},
        intensiteDouleurs: _symptomes.contains(_douleurs) ? _intensite : null,
        humeurs: {..._humeurs},
        commentaire: _commentaire.text.trim(),
      ),
    );
    messenger.showSnackBar(const SnackBar(content: Text('Enregistré.')));
    if (!mounted) return;
    if (context.canPop()) {
      context.pop();
    } else {
      context.go('/');
    }
  }

  @override
  Widget build(BuildContext context) {
    final estAujourdhui = _date == dateSeule(DateTime.now());
    final titre = estAujourdhui
        ? "Aujourd'hui · ${jourMoisCourt(_date)}"
        : jourMoisCourt(_date);

    final sopk = ProfilStore.instance.sopkSuivi;
    final liste = [...symptomesCommuns, if (sopk) ...symptomesSopk];

    return AuthPage(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          EnteteRetour(titre),
          const SizedBox(height: 14),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text('Symptômes', style: _titreSection),
              if (sopk)
                const Text(
                  'Adapté à votre profil',
                  style: TextStyle(fontSize: 12, color: AppColors.violet),
                ),
            ],
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final s in liste)
                PastilleChoix(
                  label: s,
                  selectionnee: _symptomes.contains(s),
                  onTap: () => _basculer(_symptomes, s),
                ),
            ],
          ),
          if (_symptomes.contains(_douleurs)) ...[
            const SizedBox(height: 22),
            const Text('Intensité · Douleurs abdominales', style: _titreSection),
            const SizedBox(height: 10),
            SelecteurSegments(
              options: _intensites,
              selection: _intensites.indexOf(_intensite),
              selectionRose: true,
              onChanged: (i) => setState(() => _intensite = _intensites[i]),
            ),
          ],
          const SizedBox(height: 22),
          const Text('Humeur', style: _titreSection),
          const SizedBox(height: 10),
          GridView(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 3,
              mainAxisExtent: 42,
              mainAxisSpacing: 10,
              crossAxisSpacing: 10,
            ),
            children: [
              for (final h in humeursListe)
                PastilleChoix(
                  label: h,
                  etire: true,
                  selectionnee: _humeurs.contains(h),
                  onTap: () => _basculer(_humeurs, h),
                ),
            ],
          ),
          const SizedBox(height: 22),
          const Text(
            'Commentaire (facultatif)',
            style: TextStyle(fontSize: 12, color: AppColors.muted),
          ),
          const SizedBox(height: 6),
          TextField(controller: _commentaire, minLines: 3, maxLines: 6),
          const SizedBox(height: 18),
          FilledButton(
            onPressed: _enregistrer,
            child: const Text('Enregistrer'),
          ),
        ],
      ),
    );
  }
}

const _titreSection = TextStyle(
  fontSize: 14.5,
  fontWeight: FontWeight.w800,
  color: AppColors.titre,
);
