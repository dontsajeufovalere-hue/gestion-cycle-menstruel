import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/data/profil_store.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/widgets/auth_page.dart';
import 'package:mon_cycle/widgets/entete_retour.dart';

/// Profil > Paramètres du cycle (durées habituelles du profil).
class ParametresCycleScreen extends StatefulWidget {
  const ParametresCycleScreen({super.key});

  @override
  State<ParametresCycleScreen> createState() => _ParametresCycleScreenState();
}

class _ParametresCycleScreenState extends State<ParametresCycleScreen> {
  late int _cycle;
  late int _regles;

  @override
  void initState() {
    super.initState();
    _cycle = ProfilStore.instance.dureeCycle;
    _regles = ProfilStore.instance.dureeRegles;
  }

  Future<void> _enregistrer() async {
    final messenger = ScaffoldMessenger.of(context);
    final p = ProfilStore.instance;
    p.dureeCycle = _cycle;
    p.dureeRegles = _regles;
    await p.enregistrer();
    messenger.showSnackBar(
      const SnackBar(content: Text('Paramètres enregistrés. Estimations recalculées.')),
    );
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
          const EnteteRetour('Paramètres du cycle', retourVers: '/profil'),
          const SizedBox(height: 14),
          _Reglage(
            titre: 'Durée habituelle du cycle',
            sousTitre: 'De 15 à 90 jours',
            valeur: _cycle,
            min: 15,
            max: 90,
            onChanged: (v) => setState(() => _cycle = v),
          ),
          const SizedBox(height: 12),
          _Reglage(
            titre: 'Durée habituelle des règles',
            sousTitre: 'De 1 à 15 jours',
            valeur: _regles,
            min: 1,
            max: 15,
            onChanged: (v) => setState(() => _regles = v),
          ),
          const SizedBox(height: 18),
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: AppColors.lavande,
              borderRadius: BorderRadius.circular(12),
            ),
            child: const Text(
              'Ces valeurs servent aux premières estimations. Elles sont ensuite remplacées par la moyenne de vos cycles réellement enregistrés.',
              style: TextStyle(fontSize: 12.5, height: 1.4, color: AppColors.titre),
            ),
          ),
          const SizedBox(height: 32),
          FilledButton(onPressed: _enregistrer, child: const Text('Enregistrer')),
        ],
      ),
    );
  }
}

class _Reglage extends StatelessWidget {
  final String titre;
  final String sousTitre;
  final int valeur;
  final int min;
  final int max;
  final ValueChanged<int> onChanged;

  const _Reglage({
    required this.titre,
    required this.sousTitre,
    required this.valeur,
    required this.min,
    required this.max,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppColors.line),
      ),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  titre,
                  style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 2),
                Text(
                  sousTitre,
                  style: const TextStyle(fontSize: 12, color: AppColors.muted),
                ),
              ],
            ),
          ),
          IconButton(
            onPressed: valeur > min ? () => onChanged(valeur - 1) : null,
            icon: const Icon(Icons.remove_circle_outline),
            color: AppColors.primary,
          ),
          SizedBox(
            width: 48,
            child: Text(
              '$valeur j',
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w800,
                color: AppColors.titre,
              ),
            ),
          ),
          IconButton(
            onPressed: valeur < max ? () => onChanged(valeur + 1) : null,
            icon: const Icon(Icons.add_circle_outline),
            color: AppColors.primary,
          ),
        ],
      ),
    );
  }
}
