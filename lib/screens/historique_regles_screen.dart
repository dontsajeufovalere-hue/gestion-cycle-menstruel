import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/models/regles.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/utils/dates.dart';
import 'package:mon_cycle/widgets/entete_retour.dart';

/// Profil > Historique menstruel.
class HistoriqueReglesScreen extends StatelessWidget {
  const HistoriqueReglesScreen({super.key});

  Future<void> _supprimer(BuildContext context) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: const Text('Supprimer ces règles ?'),
        content: const Text(
          'Seules les règles les plus récentes peuvent être supprimées. Les estimations seront recalculées.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(c, false),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(c, true),
            style: TextButton.styleFrom(foregroundColor: AppColors.erreur),
            child: const Text('Supprimer'),
          ),
        ],
      ),
    );
    if (ok == true) await CycleStore.instance.supprimerDernieresRegles();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: ListenableBuilder(
          listenable: CycleStore.instance,
          builder: (context, _) {
            final liste = CycleStore.instance.regles.reversed.toList();
            return ListView(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
              children: [
                const EnteteRetour('Historique menstruel', retourVers: '/profil'),
                const Padding(
                  padding: EdgeInsets.only(left: 16, bottom: 14),
                  child: Text(
                    'Retrouver les périodes enregistrées',
                    style: TextStyle(fontSize: 13, color: AppColors.muted),
                  ),
                ),
                _Carte(
                  child: const Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Dernières menstruations',
                        style: TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.w700,
                          color: AppColors.text,
                        ),
                      ),
                      SizedBox(height: 4),
                      Text(
                        'Consulte les périodes déjà enregistrées',
                        style: TextStyle(fontSize: 13, color: AppColors.muted),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
                if (liste.isEmpty)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 24),
                    child: Center(
                      child: Text(
                        'Aucune règle enregistrée pour le moment.',
                        style: TextStyle(color: AppColors.muted),
                      ),
                    ),
                  )
                else
                  for (var i = 0; i < liste.length; i++)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: _CarteRegles(
                        regles: liste[i],
                        supprimable: i == 0,
                        onSupprimer: () => _supprimer(context),
                      ),
                    ),
                const SizedBox(height: 12),
                FilledButton(
                  onPressed: () => context.push('/regles'),
                  child: const Text('+ Ajouter des règles'),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _Carte extends StatelessWidget {
  final Widget child;
  const _Carte({required this.child});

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

class _CarteRegles extends StatelessWidget {
  final Regles regles;
  final bool supprimable;
  final VoidCallback onSupprimer;
  const _CarteRegles({
    required this.regles,
    required this.supprimable,
    required this.onSupprimer,
  });

  @override
  Widget build(BuildContext context) {
    final fin = regles.fin;
    final titre = fin == null
        ? '${dateComplete(regles.debut)} – en cours'
        : plageLongue(regles.debut, fin);
    final duree = fin == null
        ? 'en cours'
        : '${joursEntre(regles.debut, fin) + 1} jours';

    return _Carte(
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  titre,
                  style: const TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w700,
                    color: AppColors.text,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  'Durée : $duree • Flux : ${regles.flux.toLowerCase()}',
                  style: const TextStyle(fontSize: 12.5, color: AppColors.muted),
                ),
                if (regles.commentaire.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(
                    regles.commentaire,
                    style: const TextStyle(fontSize: 12.5, color: AppColors.text),
                  ),
                ],
              ],
            ),
          ),
          if (supprimable)
            IconButton(
              onPressed: onSupprimer,
              icon: const Icon(Icons.delete_outline, color: AppColors.muted),
              tooltip: 'Supprimer',
            ),
        ],
      ),
    );
  }
}
