import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/theme/app_theme.dart';

/// Flèche de retour + titre, en haut des écrans de saisie.
class EnteteRetour extends StatelessWidget {
  final String titre;
  final String retourVers; // où aller s'il n'y a pas d'écran précédent
  const EnteteRetour(this.titre, {super.key, this.retourVers = '/'});

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        IconButton(
          onPressed: () => context.canPop() ? context.pop() : context.go(retourVers),
          icon: const Icon(Icons.arrow_back, color: AppColors.titre),
          tooltip: 'Retour',
        ),
        const SizedBox(width: 4),
        Expanded(
          child: Text(
            titre,
            style: const TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w800,
              color: AppColors.titre,
            ),
          ),
        ),
      ],
    );
  }
}
