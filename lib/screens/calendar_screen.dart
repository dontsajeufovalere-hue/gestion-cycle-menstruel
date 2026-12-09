import 'package:flutter/material.dart';
import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/data/prevision_actuelle.dart';
import 'package:mon_cycle/data/profil_store.dart';
import 'package:mon_cycle/logic/cycle_calculs.dart';
import 'package:mon_cycle/models/regles.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/utils/dates.dart';
import 'package:mon_cycle/widgets/boutons_actions.dart';
import 'package:mon_cycle/widgets/cercle_pointille.dart';
import 'package:mon_cycle/widgets/pastille.dart';
import 'package:mon_cycle/widgets/selecteur_segments.dart';

class CalendarScreen extends StatefulWidget {
  const CalendarScreen({super.key});

  @override
  State<CalendarScreen> createState() => _CalendarScreenState();
}

class _CalendarScreenState extends State<CalendarScreen> {
  late DateTime _mois;
  late DateTime _selection;
  int _onglet = 0; // 0 = Mois, 1 = Jour

  @override
  void initState() {
    super.initState();
    final auj = dateSeule(DateTime.now());
    _mois = DateTime(auj.year, auj.month);
    _selection = auj;
  }

  void _changerMois(int delta) =>
      setState(() => _mois = DateTime(_mois.year, _mois.month + delta));

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: ListenableBuilder(
          listenable: Listenable.merge([CycleStore.instance, ProfilStore.instance]),
          builder: (context, _) {
            final regles = CycleStore.instance.regles;
            final aujourdhui = dateSeule(DateTime.now());
            final prevision = previsionActuelle();
            return ListView(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
              children: [
                const Text(
                  'Calendrier',
                  style: TextStyle(
                    fontSize: 26,
                    fontWeight: FontWeight.w800,
                    color: AppColors.titre,
                  ),
                ),
                const SizedBox(height: 14),
                SelecteurSegments(
                  options: const ['Mois', 'Jour'],
                  selection: _onglet,
                  onChanged: (i) => setState(() => _onglet = i),
                ),
                const SizedBox(height: 16),
                if (_onglet == 0)
                  ..._vueMois(regles, prevision, aujourdhui)
                else
                  ..._vueJour(regles, prevision, aujourdhui),
              ],
            );
          },
        ),
      ),
    );
  }

  // ---------------------------------------------------------------- Mois
  List<Widget> _vueMois(
      List<Regles> regles, Prevision? prevision, DateTime aujourdhui) {
    final premier = DateTime(_mois.year, _mois.month, 1);
    final nbJours = DateTime(_mois.year, _mois.month + 1, 0).day;
    final decalage = premier.weekday - 1; // la semaine commence le lundi

    final cellules = <Widget>[
      for (var i = 0; i < decalage; i++) const SizedBox.shrink(),
      for (var d = 1; d <= nbJours; d++)
        _CelluleJour(
          jour: DateTime(_mois.year, _mois.month, d),
          type: typeDuJour(
              DateTime(_mois.year, _mois.month, d), regles, prevision, aujourdhui),
          estAujourdhui: DateTime(_mois.year, _mois.month, d) == aujourdhui,
          onTap: () => setState(() {
            _selection = DateTime(_mois.year, _mois.month, d);
            _onglet = 1;
          }),
        ),
    ];

    return [
      Row(
        children: [
          IconButton(
            onPressed: () => _changerMois(-1),
            icon: const Icon(Icons.chevron_left, color: AppColors.titre),
            tooltip: 'Mois précédent',
          ),
          Expanded(
            child: Text(
              moisAnnee(_mois),
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.w800,
                color: AppColors.titre,
              ),
            ),
          ),
          IconButton(
            onPressed: () => _changerMois(1),
            icon: const Icon(Icons.chevron_right, color: AppColors.titre),
            tooltip: 'Mois suivant',
          ),
        ],
      ),
      const SizedBox(height: 6),
      Row(
        children: [
          for (final l in const ['L', 'M', 'M', 'J', 'V', 'S', 'D'])
            Expanded(
              child: Center(
                child: Text(
                  l,
                  style: const TextStyle(
                    fontSize: 12.5,
                    fontWeight: FontWeight.w700,
                    color: AppColors.muted,
                  ),
                ),
              ),
            ),
        ],
      ),
      const SizedBox(height: 8),
      GridView(
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
          crossAxisCount: 7,
          mainAxisExtent: 46,
        ),
        children: cellules,
      ),
      const SizedBox(height: 18),
      const _Legende(),
      const SizedBox(height: 14),
      Container(
        width: double.infinity,
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: AppColors.lavande,
          borderRadius: BorderRadius.circular(12),
        ),
        child: Text(
          regles.isEmpty
              ? 'Enregistrez vos règles depuis l\'accueil pour voir les estimations ici.'
              : 'Les jours en pointillés sont des estimations.',
          style: const TextStyle(fontSize: 12.5, color: AppColors.titre),
        ),
      ),
    ];
  }

  // ---------------------------------------------------------------- Jour
  List<Widget> _vueJour(
      List<Regles> regles, Prevision? prevision, DateTime aujourdhui) {
    final type = typeDuJour(_selection, regles, prevision, aujourdhui);
    final entree = CycleStore.instance.entree(_selection);
    final futur = _selection.isAfter(aujourdhui);
    final numero = futur ? null : jourDuCycle(regles, _selection);

    final (libelle, couleur) = switch (type) {
      TypeJour.regles => ('Jour de règles', AppColors.primary),
      TypeJour.ovulation => ('Ovulation estimée', AppColors.jaune),
      TypeJour.reglesEstimees => ('Règles estimées', AppColors.primary),
      TypeJour.aucun => ('Aucun événement', AppColors.muted),
    };

    return [
      Row(
        children: [
          IconButton(
            onPressed: () =>
                setState(() => _selection = ajouterJours(_selection, -1)),
            icon: const Icon(Icons.chevron_left, color: AppColors.titre),
            tooltip: 'Jour précédent',
          ),
          Expanded(
            child: Text(
              dateLongue(_selection),
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w800,
                color: AppColors.titre,
              ),
            ),
          ),
          IconButton(
            onPressed: () =>
                setState(() => _selection = ajouterJours(_selection, 1)),
            icon: const Icon(Icons.chevron_right, color: AppColors.titre),
            tooltip: 'Jour suivant',
          ),
        ],
      ),
      const SizedBox(height: 10),
      Container(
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
              libelle,
              style: TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.w800,
                color: couleur,
              ),
            ),
            if (numero != null) ...[
              const SizedBox(height: 2),
              Text(
                'Jour $numero du cycle',
                style: const TextStyle(fontSize: 13, color: AppColors.muted),
              ),
            ],
            const SizedBox(height: 14),
            if (entree == null)
              const Text(
                'Aucun symptôme enregistré pour ce jour.',
                style: TextStyle(fontSize: 13, color: AppColors.muted),
              )
            else ...[
              if (entree.symptomes.isNotEmpty) ...[
                const _TitreSection('Symptômes'),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    for (final s in entree.symptomes)
                      Pastille(
                        s == 'Douleurs abdo.' && entree.intensiteDouleurs != null
                            ? '$s · ${entree.intensiteDouleurs}'
                            : s,
                        tailleTexte: 12,
                      ),
                  ],
                ),
                const SizedBox(height: 12),
              ],
              if (entree.humeurs.isNotEmpty) ...[
                const _TitreSection('Humeur'),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    for (final h in entree.humeurs) Pastille(h, tailleTexte: 12),
                  ],
                ),
                const SizedBox(height: 12),
              ],
              if (entree.commentaire.isNotEmpty) ...[
                const _TitreSection('Commentaire'),
                Text(entree.commentaire, style: const TextStyle(fontSize: 13.5)),
              ],
            ],
          ],
        ),
      ),
      const SizedBox(height: 14),
      if (futur)
        const Text(
          'Les symptômes se saisissent pour aujourd\'hui ou un jour passé.',
          style: TextStyle(fontSize: 12.5, color: AppColors.muted),
        )
      else
        BoutonsActions(dateSymptomes: _selection),
    ];
  }
}

class _TitreSection extends StatelessWidget {
  final String texte;
  const _TitreSection(this.texte);

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 8),
        child: Text(
          texte,
          style: const TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w700,
            color: AppColors.titre,
          ),
        ),
      );
}

/// Un jour de la grille du mois.
class _CelluleJour extends StatelessWidget {
  final DateTime jour;
  final TypeJour type;
  final bool estAujourdhui;
  final VoidCallback onTap;

  const _CelluleJour({
    required this.jour,
    required this.type,
    required this.estAujourdhui,
    required this.onTap,
  });

  static const double _taille = 38;

  @override
  Widget build(BuildContext context) {
    final numero = '${jour.day}';
    const normal = TextStyle(fontSize: 14, color: AppColors.text);
    const blanc = TextStyle(
      fontSize: 14,
      fontWeight: FontWeight.w700,
      color: Colors.white,
    );

    Widget plein(Color couleur, {Color? bordure}) => Container(
          width: _taille,
          height: _taille,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: couleur,
            border: bordure == null ? null : Border.all(color: bordure, width: 3),
          ),
          child: Text(numero, style: blanc),
        );

    Widget cercle;
    if (estAujourdhui && type != TypeJour.regles) {
      cercle = plein(AppColors.violet);
    } else {
      switch (type) {
        case TypeJour.regles:
          cercle = plein(AppColors.primary,
              bordure: estAujourdhui ? AppColors.violet : null);
        case TypeJour.ovulation:
          cercle = Container(
            width: _taille,
            height: _taille,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              border: Border.all(color: AppColors.jaune, width: 2),
            ),
            child: Text(numero, style: normal),
          );
        case TypeJour.reglesEstimees:
          cercle = CerclePointille(
            taille: _taille,
            couleur: AppColors.primary,
            enfant: Text(numero, style: normal),
          );
        case TypeJour.aucun:
          cercle = SizedBox(
            width: _taille,
            height: _taille,
            child: Center(child: Text(numero, style: normal)),
          );
      }
    }

    return InkWell(
      customBorder: const CircleBorder(),
      onTap: onTap,
      child: Center(child: cercle),
    );
  }
}

class _Legende extends StatelessWidget {
  const _Legende();

  @override
  Widget build(BuildContext context) {
    const style = TextStyle(fontSize: 12.5, color: AppColors.text);
    return Wrap(
      alignment: WrapAlignment.center,
      spacing: 22,
      runSpacing: 8,
      children: [
        Row(mainAxisSize: MainAxisSize.min, children: [
          Container(
            width: 16,
            height: 16,
            decoration: const BoxDecoration(
              color: AppColors.primary,
              shape: BoxShape.circle,
            ),
          ),
          const SizedBox(width: 8),
          const Text('Règles', style: style),
        ]),
        Row(mainAxisSize: MainAxisSize.min, children: [
          Container(
            width: 16,
            height: 16,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              border: Border.all(color: AppColors.jaune, width: 2),
            ),
          ),
          const SizedBox(width: 8),
          const Text('Ovulation (est.)', style: style),
        ]),
        const Row(mainAxisSize: MainAxisSize.min, children: [
          CerclePointille(taille: 18, couleur: AppColors.primary),
          SizedBox(width: 8),
          Text('Règles (est.)', style: style),
        ]),
      ],
    );
  }
}
