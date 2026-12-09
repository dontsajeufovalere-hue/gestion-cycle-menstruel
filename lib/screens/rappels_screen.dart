import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/data/profil_store.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/widgets/auth_page.dart';
import 'package:mon_cycle/widgets/entete_retour.dart';
import 'package:mon_cycle/widgets/ligne_profil.dart';

/// Profil > Rappels. Les préférences sont enregistrées ; l'envoi réel de
/// notifications viendra plus tard.
class RappelsScreen extends StatefulWidget {
  const RappelsScreen({super.key});

  @override
  State<RappelsScreen> createState() => _RappelsScreenState();
}

class _RappelsScreenState extends State<RappelsScreen> {
  late bool _regles;
  late bool _saisie;
  late bool _verrouille;
  late String _heure;

  @override
  void initState() {
    super.initState();
    final p = ProfilStore.instance;
    _regles = p.rappelRegles;
    _saisie = p.rappelSaisie;
    _verrouille = p.contenuVerrouille;
    _heure = p.heureRappel;
  }

  TimeOfDay get _temps {
    final parties = _heure.split(':');
    return TimeOfDay(hour: int.parse(parties[0]), minute: int.parse(parties[1]));
  }

  Future<void> _choisirHeure() async {
    final choix = await showTimePicker(
      context: context,
      initialTime: _temps,
      helpText: 'Heure des rappels',
    );
    if (choix == null) return;
    setState(() {
      _heure =
          '${choix.hour.toString().padLeft(2, '0')}:${choix.minute.toString().padLeft(2, '0')}';
    });
  }

  Future<void> _enregistrer() async {
    final messenger = ScaffoldMessenger.of(context);
    final p = ProfilStore.instance;
    p.rappelRegles = _regles;
    p.rappelSaisie = _saisie;
    p.contenuVerrouille = _verrouille;
    p.heureRappel = _heure;
    await p.enregistrer();
    messenger.showSnackBar(const SnackBar(content: Text('Rappels enregistrés.')));
    if (!mounted) return;
    if (context.canPop()) {
      context.pop();
    } else {
      context.go('/profil');
    }
  }

  @override
  Widget build(BuildContext context) {
    return AuthPage(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const EnteteRetour('Rappels', retourVers: '/profil'),
          const SizedBox(height: 12),
          LigneProfil(
            titre: 'Avant mes prochaines règles',
            sousTitre: '2 jours avant · $_heure',
            fin: Switch(value: _regles, onChanged: (v) => setState(() => _regles = v)),
          ),
          LigneProfil(
            titre: 'Rappel de saisie quotidienne',
            sousTitre: 'Chaque soir · 20:30',
            fin: Switch(value: _saisie, onChanged: (v) => setState(() => _saisie = v)),
          ),
          LigneProfil(
            titre: "Afficher le contenu à l'écran verrouillé",
            sousTitre: 'Désactivé par défaut (confidentialité)',
            fin: Switch(
              value: _verrouille,
              onChanged: (v) => setState(() => _verrouille = v),
            ),
          ),
          const SizedBox(height: 4),
          ChampDateHeure(label: 'Heure des rappels', valeur: _heure, onTap: _choisirHeure),
          const SizedBox(height: 22),
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: AppColors.lavande,
              borderRadius: BorderRadius.circular(12),
            ),
            child: const Text(
              'Une notification basée sur une estimation peut être inexacte. Vous pouvez la désactiver à tout moment.',
              style: TextStyle(fontSize: 12.5, height: 1.4, color: AppColors.titre),
            ),
          ),
          const SizedBox(height: 40),
          FilledButton(onPressed: _enregistrer, child: const Text('Enregistrer')),
        ],
      ),
    );
  }
}

/// Champ qui ouvre un sélecteur d'heure au toucher.
class ChampDateHeure extends StatelessWidget {
  final String label;
  final String valeur;
  final VoidCallback onTap;
  const ChampDateHeure({
    super.key,
    required this.label,
    required this.valeur,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: const TextStyle(fontSize: 12, color: AppColors.muted)),
        const SizedBox(height: 6),
        InkWell(
          borderRadius: BorderRadius.circular(14),
          onTap: onTap,
          child: Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 16),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: AppColors.line),
            ),
            child: Text(valeur, style: const TextStyle(fontSize: 14.5)),
          ),
        ),
      ],
    );
  }
}
