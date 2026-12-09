import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/data/assistant_store.dart';
import 'package:mon_cycle/data/comptes_locaux.dart';
import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/data/profil_store.dart';
import 'package:mon_cycle/data/session.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/widgets/ligne_profil.dart';

/// Onglet « Profil » : le point d'entrée de toutes les autres pages.
class ProfilScreen extends StatefulWidget {
  const ProfilScreen({super.key});

  @override
  State<ProfilScreen> createState() => _ProfilScreenState();
}

class _ProfilScreenState extends State<ProfilScreen> {
  void _message(String texte) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(texte)));
  }

  String _sousTitreSante(ProfilStore p) {
    final parties = [
      if (p.sopkDeclare) p.sopkActif ? 'SOPK' : 'SOPK (en pause)',
      if (p.maladieGenetique) 'maladie génétique',
    ];
    return parties.isEmpty ? 'Facultatif' : parties.join(' · ');
  }

  Future<void> _exporter() async {
    final donnees = {
      'compte': {'email': Session.email, 'nom': Session.nom},
      'profil': ProfilStore.instance.toJson(),
      ...CycleStore.instance.exporter(),
    };
    await Clipboard.setData(
      ClipboardData(text: const JsonEncoder.withIndent('  ').convert(donnees)),
    );
    _message('Vos données ont été copiées (format JSON) dans le presse-papiers.');
  }

  Future<void> _signaler() async {
    final controleur = TextEditingController();
    final envoye = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: const Text('Signaler un problème'),
        content: TextField(
          controller: controleur,
          minLines: 3,
          maxLines: 5,
          decoration: const InputDecoration(hintText: 'Décrivez le problème…'),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(c, false),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(c, controleur.text.trim().isNotEmpty),
            child: const Text('Envoyer'),
          ),
        ],
      ),
    );
    if (envoye == true) _message('Merci, votre message a été transmis.');
  }

  void _oublierLaSession() {
    Session.nom = '';
    Session.email = '';
    CycleStore.instance.fermerSession();
    ProfilStore.instance.fermerSession();
    AssistantStore.instance.reinitialiser();
  }

  void _deconnexion() {
    _oublierLaSession();
    context.go('/connexion');
  }

  Future<void> _supprimerCompte() async {
    final mdp = TextEditingController();
    final confirme = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: const Text('Supprimer mon compte ?'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Votre compte et toutes vos données seront supprimés définitivement. Saisissez votre mot de passe pour confirmer.',
              style: TextStyle(fontSize: 14, height: 1.4),
            ),
            const SizedBox(height: 14),
            TextField(
              controller: mdp,
              obscureText: true,
              decoration: const InputDecoration(hintText: 'Mot de passe'),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(c, false),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(c, mdp.text.isNotEmpty),
            style: TextButton.styleFrom(foregroundColor: AppColors.erreur),
            child: const Text('Supprimer'),
          ),
        ],
      ),
    );
    if (confirme != true || !mounted) return;

    final messenger = ScaffoldMessenger.of(context);
    final email = Session.email;
    await CycleStore.instance.supprimerDonnees();
    await ProfilStore.instance.supprimer();
    await ComptesLocaux.supprimer(email);
    _oublierLaSession();
    messenger.showSnackBar(const SnackBar(content: Text('Votre compte a été supprimé.')));
    if (!mounted) return;
    context.go('/bienvenue');
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: ListenableBuilder(
          listenable: ProfilStore.instance,
          builder: (context, _) {
            final p = ProfilStore.instance;
            final nom = Session.nom.isEmpty ? 'Mon compte' : Session.nom;
            final initiale = (Session.nom.isNotEmpty
                    ? Session.nom
                    : (Session.email.isNotEmpty ? Session.email : '?'))
                .substring(0, 1)
                .toUpperCase();

            return ListView(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
              children: [
                const Text(
                  'Profil et confidentialité',
                  style: TextStyle(
                    fontSize: 24,
                    fontWeight: FontWeight.w800,
                    color: AppColors.titre,
                  ),
                ),
                const SizedBox(height: 18),
                Row(
                  children: [
                    Container(
                      width: 64,
                      height: 64,
                      alignment: Alignment.center,
                      decoration: const BoxDecoration(
                        color: Color(0xFFF6B8C8),
                        shape: BoxShape.circle,
                      ),
                      child: Text(
                        initiale,
                        style: const TextStyle(
                          fontSize: 28,
                          fontWeight: FontWeight.w800,
                          color: AppColors.titre,
                        ),
                      ),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            nom,
                            style: const TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.w800,
                              color: AppColors.titre,
                            ),
                          ),
                          if (Session.email.isNotEmpty) ...[
                            const SizedBox(height: 4),
                            Text(
                              Session.email,
                              style: const TextStyle(
                                fontSize: 13,
                                color: AppColors.muted,
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 22),

                const _TitreGroupe('Mon suivi'),
                LigneProfil(
                  titre: 'Historique menstruel',
                  sousTitre: 'Retrouver les périodes enregistrées',
                  onTap: () => context.push('/profil/historique-regles'),
                ),
                LigneProfil(
                  titre: 'Historique des symptômes',
                  sousTitre: 'Consulter les saisies quotidiennes',
                  onTap: () => context.push('/profil/historique-symptomes'),
                ),
                LigneProfil(
                  titre: 'Statistiques',
                  sousTitre: 'Durée des cycles et symptômes fréquents',
                  onTap: () => context.push('/profil/statistiques'),
                ),
                LigneProfil(
                  titre: 'Mon bien-être',
                  sousTitre: 'Sommeil, activité, hydratation · facultatif',
                  onTap: () => context.push('/bien-etre'),
                ),

                const SizedBox(height: 8),
                const _TitreGroupe('Paramètres'),
                LigneProfil(
                  titre: 'Paramètres du cycle',
                  sousTitre: 'Cycle ${p.dureeCycle} j · Règles ${p.dureeRegles} j',
                  onTap: () => context.push('/parametres-cycle'),
                ),
                LigneProfil(
                  titre: 'Ma situation de santé',
                  sousTitre: _sousTitreSante(p),
                  onTap: () => context.push('/situation-sante'),
                ),
                LigneProfil(
                  titre: "Partage avec le service d'IA",
                  sousTitre: 'Données minimales · sur consentement',
                  fin: Switch(
                    value: p.partageIA,
                    onChanged: (v) {
                      p.partageIA = v;
                      p.enregistrer();
                    },
                  ),
                ),
                LigneProfil(
                  titre: 'Mode confidentialité',
                  sousTitre: 'Masquer les notifications intimes',
                  fin: Switch(
                    value: p.modeConfidentialite,
                    onChanged: (v) {
                      p.modeConfidentialite = v;
                      p.enregistrer();
                    },
                  ),
                ),
                LigneProfil(
                  titre: 'Rappels',
                  onTap: () => context.push('/rappels'),
                ),
                LigneProfil(titre: 'Exporter mes données', onTap: _exporter),
                LigneProfil(titre: 'Signaler un problème', onTap: _signaler),

                const SizedBox(height: 10),
                InkWell(
                  borderRadius: BorderRadius.circular(14),
                  onTap: _supprimerCompte,
                  child: Container(
                    width: double.infinity,
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 17),
                    decoration: BoxDecoration(
                      color: AppColors.erreurFond,
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(color: AppColors.erreur.withValues(alpha: 0.7)),
                    ),
                    child: const Text(
                      'Supprimer mon compte et mes données',
                      style: TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: AppColors.erreur,
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 18),
                Center(
                  child: TextButton(
                    onPressed: _deconnexion,
                    style: TextButton.styleFrom(
                      foregroundColor: AppColors.primary,
                      textStyle: const TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    child: const Text('Se déconnecter'),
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

class _TitreGroupe extends StatelessWidget {
  final String texte;
  const _TitreGroupe(this.texte);

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(left: 2, bottom: 10),
        child: Text(
          texte,
          style: const TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w700,
            color: AppColors.muted,
          ),
        ),
      );
}
