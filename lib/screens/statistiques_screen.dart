import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:mon_cycle/data/catalogues.dart';
import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/logic/statistiques.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/widgets/entete_retour.dart';

/// Profil > Statistiques (page « Historique » de la maquette).
class StatistiquesScreen extends StatelessWidget {
  const StatistiquesScreen({super.key});

  void _message(BuildContext context, String texte) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(texte)));
  }

  Future<void> _exporter(BuildContext context, StatsCycles stats,
      List<FrequenceSymptome> freq) async {
    final recap = {
      'cycles': {
        'nombre': stats.nombre,
        'moyenne': stats.moyenne,
        'minimum': stats.minimum,
        'maximum': stats.maximum,
        'derniers': stats.derniersCycles,
      },
      'symptomesFrequents': [
        for (final f in freq) {'symptome': nomLong(f.nom), 'jours': f.jours},
      ],
    };
    await Clipboard.setData(
      ClipboardData(text: const JsonEncoder.withIndent('  ').convert(recap)),
    );
    if (context.mounted) {
      _message(context, 'Récapitulatif copié dans le presse-papiers.');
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
            final store = CycleStore.instance;
            final stats = calculerStatsCycles(store.regles);
            final freq = frequenceSymptomes(store.saisies.map((e) => e.value));

            return ListView(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
              children: [
                const EnteteRetour('Historique', retourVers: '/profil'),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: _CarteChiffre(
                        valeur: stats.moyenne == null ? '–' : formatJours(stats.moyenne!),
                        libelle: 'Moyenne',
                        accent: true,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: _CarteChiffre(
                        valeur: stats.minimum == null ? '–' : formatJours(stats.minimum!),
                        libelle: 'Minimum',
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: _CarteChiffre(
                        valeur: stats.maximum == null ? '–' : formatJours(stats.maximum!),
                        libelle: 'Maximum',
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                _Cadre(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Durée des cycles',
                        style: TextStyle(
                          fontSize: 14.5,
                          fontWeight: FontWeight.w800,
                          color: AppColors.titre,
                        ),
                      ),
                      const SizedBox(height: 14),
                      if (stats.derniersCycles.isEmpty)
                        const Padding(
                          padding: EdgeInsets.symmetric(vertical: 36),
                          child: Center(
                            child: Text(
                              'Enregistrez au moins deux règles pour voir la durée de vos cycles.',
                              textAlign: TextAlign.center,
                              style: TextStyle(fontSize: 13, color: AppColors.muted),
                            ),
                          ),
                        )
                      else
                        _Barres(durees: stats.derniersCycles),
                    ],
                  ),
                ),
                const SizedBox(height: 20),
                const Padding(
                  padding: EdgeInsets.only(left: 2, bottom: 12),
                  child: Text(
                    'Symptômes fréquents',
                    style: TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w800,
                      color: AppColors.titre,
                    ),
                  ),
                ),
                if (freq.isEmpty)
                  const Padding(
                    padding: EdgeInsets.only(left: 2, bottom: 12),
                    child: Text(
                      'Aucun symptôme enregistré pour le moment.',
                      style: TextStyle(fontSize: 13, color: AppColors.muted),
                    ),
                  )
                else
                  for (final f in freq.take(4))
                    _LigneFrequence(
                      nom: f.nom,
                      part: f.jours / freq.first.jours,
                    ),
                const SizedBox(height: 4),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: AppColors.lavande,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        stats.ecart == null
                            ? 'Écart entre cycles : pas encore calculable.'
                            : 'Écart entre cycles : ${stats.ecart} j (${stats.minimum} à ${stats.maximum} j).',
                        style: const TextStyle(
                          fontSize: 12.5,
                          fontWeight: FontWeight.w700,
                          color: AppColors.titre,
                        ),
                      ),
                      const SizedBox(height: 2),
                      InkWell(
                        onTap: () => _message(context,
                            'Bientôt : trouver un professionnel de santé près de vous.'),
                        child: const Text(
                          'Au-delà de 7 j : en parler à un gynécologue ›',
                          style: TextStyle(
                            fontSize: 12.5,
                            fontWeight: FontWeight.w700,
                            color: AppColors.primary,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 14),
                Padding(
                  padding: const EdgeInsets.only(left: 2),
                  child: Wrap(
                    children: [
                      Text(
                        'Calculé sur ${stats.nombre} cycle${stats.nombre > 1 ? 's' : ''} · ',
                        style: const TextStyle(
                          fontSize: 12.5,
                          fontWeight: FontWeight.w700,
                          color: AppColors.primary,
                        ),
                      ),
                      InkWell(
                        onTap: () => _exporter(context, stats, freq),
                        child: const Text(
                          'Exporter le récapitulatif',
                          style: TextStyle(
                            fontSize: 12.5,
                            fontWeight: FontWeight.w700,
                            color: AppColors.primary,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _Cadre extends StatelessWidget {
  final Widget child;
  const _Cadre({required this.child});

  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: AppColors.line),
        ),
        child: child,
      );
}

class _CarteChiffre extends StatelessWidget {
  final String valeur;
  final String libelle;
  final bool accent;
  const _CarteChiffre({
    required this.valeur,
    required this.libelle,
    this.accent = false,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.line),
      ),
      child: Column(
        children: [
          Text(
            valeur,
            style: TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w800,
              color: accent ? AppColors.primary : AppColors.titre,
            ),
          ),
          const SizedBox(height: 6),
          Text(libelle, style: const TextStyle(fontSize: 12, color: AppColors.muted)),
        ],
      ),
    );
  }
}

/// Barres des derniers cycles ; la plus récente est en rose foncé.
class _Barres extends StatelessWidget {
  final List<int> durees;
  const _Barres({required this.durees});

  @override
  Widget build(BuildContext context) {
    final plusCourt = durees.reduce((a, b) => a < b ? a : b);
    final plusLong = durees.reduce((a, b) => a > b ? a : b);
    final etendue = (plusLong - plusCourt).clamp(1, 1000);

    double hauteur(int v) =>
        plusLong == plusCourt ? 100 : 60 + (v - plusCourt) / etendue * 80;

    return SizedBox(
      height: 180,
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.end,
        mainAxisAlignment: MainAxisAlignment.spaceEvenly,
        children: [
          for (var i = 0; i < durees.length; i++)
            Column(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                Container(
                  width: 34,
                  height: hauteur(durees[i]),
                  decoration: BoxDecoration(
                    color: i == durees.length - 1
                        ? AppColors.primary
                        : const Color(0xFFF6B8C8),
                    borderRadius: BorderRadius.circular(8),
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  '${durees[i]} j',
                  style: const TextStyle(fontSize: 12, color: AppColors.muted),
                ),
              ],
            ),
        ],
      ),
    );
  }
}

class _LigneFrequence extends StatelessWidget {
  final String nom;
  final double part; // 0 à 1
  const _LigneFrequence({required this.nom, required this.part});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Row(
        children: [
          SizedBox(
            width: 112,
            child: Text(
              nom,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 13.5, color: AppColors.text),
            ),
          ),
          Expanded(
            child: ClipRRect(
              borderRadius: BorderRadius.circular(999),
              child: LinearProgressIndicator(
                value: part.clamp(0.04, 1.0),
                minHeight: 10,
                backgroundColor: AppColors.lavande,
                valueColor: const AlwaysStoppedAnimation(AppColors.violet),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
