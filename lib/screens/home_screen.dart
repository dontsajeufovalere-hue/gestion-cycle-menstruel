import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/data/accueil_repository.dart';
import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/data/profil_store.dart';
import 'package:mon_cycle/models/accueil_info.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/utils/dates.dart';
import 'package:mon_cycle/widgets/boutons_actions.dart';
import 'package:mon_cycle/widgets/pastille.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  late Future<AccueilInfo> _futur;

  @override
  void initState() {
    super.initState();
    _futur = AccueilRepository().charger();
    CycleStore.instance.addListener(_recharger);
    ProfilStore.instance.addListener(_recharger);
  }

  void _recharger() {
    if (!mounted) return;
    setState(() => _futur = AccueilRepository().charger());
  }

  @override
  void dispose() {
    CycleStore.instance.removeListener(_recharger);
    ProfilStore.instance.removeListener(_recharger);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: FutureBuilder<AccueilInfo>(
          future: _futur,
          builder: (context, snapshot) {
            if (snapshot.hasError) {
              return const Center(
                child: Text(
                  "Impossible de charger l'accueil.",
                  style: TextStyle(color: AppColors.danger),
                ),
              );
            }
            if (!snapshot.hasData) {
              return const Center(
                child: CircularProgressIndicator(color: AppColors.primary),
              );
            }
            return _Contenu(info: snapshot.data!);
          },
        ),
      ),
    );
  }
}

class _Contenu extends StatelessWidget {
  final AccueilInfo info;
  const _Contenu({required this.info});

  @override
  Widget build(BuildContext context) {
    final cycle = info.cycle;
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
      children: [
        // En-tête
        Text(
          info.nom.isEmpty ? 'Bonjour' : 'Bonjour, ${info.nom}',
          style: const TextStyle(
            fontSize: 22,
            fontWeight: FontWeight.w800,
            color: AppColors.titre,
          ),
        ),
        const SizedBox(height: 2),
        Text(
          dateLongue(info.date),
          style: const TextStyle(fontSize: 13, color: AppColors.muted),
        ),
        const SizedBox(height: 16),

        // Carte du cycle
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: AppColors.line),
          ),
          child: Column(
            children: [
              if (info.profilSopk)
                const Align(
                  alignment: Alignment.centerRight,
                  child: Pastille('Profil : SOPK', tailleTexte: 11.5),
                ),
              const SizedBox(height: 8),
              _Anneau(jour: cycle?.jourDuCycle),
              const SizedBox(height: 18),
              if (cycle != null)
                Pastille(cycle.phase, tailleTexte: 13)
              else ...[
                const Text(
                  'Aucun cycle enregistré',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: AppColors.titre,
                  ),
                ),
                const SizedBox(height: 6),
                const Padding(
                  padding: EdgeInsets.symmetric(horizontal: 8),
                  child: Text(
                    'Enregistrez vos dernières règles pour voir votre jour de cycle et une estimation des prochaines.',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 13,
                      height: 1.4,
                      color: AppColors.muted,
                    ),
                  ),
                ),
              ],
              const SizedBox(height: 4),
            ],
          ),
        ),
        const SizedBox(height: 14),

        // Prochaines règles
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: AppColors.primarySoft,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: const Color(0xFFF8DCE5)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Prochaines règles estimées',
                style: TextStyle(fontSize: 13, color: AppColors.muted),
              ),
              const SizedBox(height: 6),
              Text(
                cycle?.prochainesRegles ?? "Pas encore d'estimation",
                style: TextStyle(
                  fontSize: cycle != null ? 19 : 17,
                  fontWeight: FontWeight.w800,
                  color: cycle != null ? AppColors.primary : AppColors.titre,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 14),

        // Boutons d'action
        const BoutonsActions(),

        // Avertissement SOPK
        if (info.avertissement != null) ...[
          const SizedBox(height: 14),
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: AppColors.lavande,
              borderRadius: BorderRadius.circular(12),
            ),
            child: Text(
              info.avertissement!,
              style: const TextStyle(
                fontSize: 12,
                height: 1.4,
                color: AppColors.titre,
              ),
            ),
          ),
        ],

        // À lire aujourd'hui
        if (info.article != null) ...[
          const SizedBox(height: 14),
          InkWell(
            borderRadius: BorderRadius.circular(14),
            onTap: () => context.go('/savoir'),
            child: Container(
              width: double.infinity,
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: AppColors.line),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    "À lire aujourd'hui",
                    style: TextStyle(fontSize: 13, color: AppColors.muted),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    info.article!.titre,
                    style: const TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w700,
                      color: AppColors.titre,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    info.article!.source,
                    style: const TextStyle(fontSize: 12, color: AppColors.muted),
                  ),
                ],
              ),
            ),
          ),
        ],
      ],
    );
  }
}

/// Anneau du jour de cycle. Sans jour (aucun cycle), il s'affiche en pâle.
class _Anneau extends StatelessWidget {
  final int? jour;
  const _Anneau({required this.jour});

  @override
  Widget build(BuildContext context) {
    final actif = jour != null;
    return Container(
      width: 150,
      height: 150,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: actif ? AppColors.primarySoft : Colors.white,
        border: Border.all(
          color: actif ? AppColors.violet : AppColors.lavande,
          width: 11,
        ),
      ),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Text(
            actif ? 'Jour $jour' : '–',
            style: TextStyle(
              fontSize: 28,
              fontWeight: FontWeight.w800,
              color: actif ? AppColors.titre : AppColors.muted,
            ),
          ),
          Text(
            actif ? 'du cycle' : 'jour du cycle',
            style: const TextStyle(fontSize: 13, color: AppColors.muted),
          ),
        ],
      ),
    );
  }
}
