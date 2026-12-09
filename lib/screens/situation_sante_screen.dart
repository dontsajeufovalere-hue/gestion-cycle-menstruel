import 'package:flutter/material.dart';
import 'package:mon_cycle/data/profil_store.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/utils/dates.dart';
import 'package:mon_cycle/widgets/auth_page.dart';
import 'package:mon_cycle/widgets/entete_retour.dart';

/// Profil > Ma situation de santé.
/// Le suivi SOPK n'existe que sur déclaration d'un diagnostic déjà posé :
/// l'application ne le déduit jamais des symptômes ou des cycles.
class SituationSanteScreen extends StatelessWidget {
  const SituationSanteScreen({super.key});

  Future<bool> _confirmer(
    BuildContext context, {
    required String titre,
    required String texte,
    required String bouton,
    bool danger = false,
  }) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text(titre),
        content: Text(texte, style: const TextStyle(fontSize: 14, height: 1.4)),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(c, false),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(c, true),
            style: danger
                ? TextButton.styleFrom(foregroundColor: AppColors.erreur)
                : null,
            child: Text(bouton),
          ),
        ],
      ),
    );
    return ok == true;
  }

  Future<void> _declarer(BuildContext context) async {
    final ok = await _confirmer(
      context,
      titre: 'Déclarer un diagnostic de SOPK',
      texte:
          'Confirmez-vous avoir un diagnostic de SOPK posé par un professionnel de santé ? Le suivi SOPK sera alors activé.',
      bouton: 'Je confirme',
    );
    if (!ok) return;
    final p = ProfilStore.instance;
    p.sopkDeclare = true;
    p.sopkActif = true;
    p.sopkDate = dateSeule(DateTime.now());
    await p.enregistrer();
  }

  Future<void> _retirer(BuildContext context) async {
    final ok = await _confirmer(
      context,
      titre: 'Retirer ma déclaration ?',
      texte:
          'Le suivi SOPK et toutes ses observations seront supprimés. Vous pourrez le déclarer à nouveau plus tard.',
      bouton: 'Retirer',
      danger: true,
    );
    if (!ok) return;
    final p = ProfilStore.instance;
    p.sopkDeclare = false;
    p.sopkActif = false;
    p.sopkDate = null;
    await p.enregistrer();
  }

  @override
  Widget build(BuildContext context) {
    return AuthPage(
      child: ListenableBuilder(
        listenable: ProfilStore.instance,
        builder: (context, _) {
          final p = ProfilStore.instance;
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const EnteteRetour('Ma situation de santé', retourVers: '/profil'),
              const SizedBox(height: 14),
              _Bloc(
                titre: 'Suivi du SOPK',
                children: [
                  const Text(
                    "Réservé aux personnes qui ont un diagnostic posé par un professionnel de santé. L'application ne déduit jamais un SOPK de vos symptômes ou de vos cycles.",
                    style: TextStyle(fontSize: 13, height: 1.45, color: AppColors.muted),
                  ),
                  const SizedBox(height: 14),
                  if (!p.sopkDeclare)
                    FilledButton(
                      onPressed: () => _declarer(context),
                      child: const Text('Déclarer un diagnostic de SOPK'),
                    )
                  else ...[
                    Row(
                      children: [
                        const Expanded(
                          child: Text(
                            'Suivi actif',
                            style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700),
                          ),
                        ),
                        Switch(
                          value: p.sopkActif,
                          onChanged: (v) {
                            p.sopkActif = v;
                            p.enregistrer();
                          },
                        ),
                      ],
                    ),
                    Text(
                      p.sopkDate == null
                          ? 'Déclaré'
                          : 'Déclaré le ${dateNumerique(p.sopkDate!)}'
                              '${p.sopkActif ? '' : ' · en pause (historique conservé)'}',
                      style: const TextStyle(fontSize: 12.5, color: AppColors.muted),
                    ),
                    const SizedBox(height: 6),
                    TextButton(
                      onPressed: () => _retirer(context),
                      style: TextButton.styleFrom(
                        foregroundColor: AppColors.erreur,
                        padding: EdgeInsets.zero,
                        alignment: Alignment.centerLeft,
                      ),
                      child: const Text('Retirer ma déclaration'),
                    ),
                  ],
                ],
              ),
              const SizedBox(height: 12),
              _Bloc(
                titre: 'Maladie génétique',
                children: [
                  Row(
                    children: [
                      const Expanded(
                        child: Text(
                          'J’ai une maladie génétique connue (facultatif)',
                          style: TextStyle(fontSize: 14, height: 1.35),
                        ),
                      ),
                      Switch(
                        value: p.maladieGenetique,
                        onChanged: (v) {
                          p.maladieGenetique = v;
                          p.enregistrer();
                        },
                      ),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 16),
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: AppColors.lavande,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: const Text(
                  'Ces informations sont facultatives et restent privées. Vous pouvez les modifier à tout moment.',
                  style: TextStyle(fontSize: 12.5, height: 1.4, color: AppColors.titre),
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}

class _Bloc extends StatelessWidget {
  final String titre;
  final List<Widget> children;
  const _Bloc({required this.titre, required this.children});

  @override
  Widget build(BuildContext context) {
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
            titre,
            style: const TextStyle(
              fontSize: 14.5,
              fontWeight: FontWeight.w800,
              color: AppColors.titre,
            ),
          ),
          const SizedBox(height: 10),
          ...children,
        ],
      ),
    );
  }
}
