import 'package:flutter/material.dart';
import 'package:mon_cycle/theme/app_theme.dart';

class BoiteErreur extends StatelessWidget {
  final String titre;
  final String message;
  const BoiteErreur({super.key, required this.titre, required this.message});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppColors.erreurFond,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppColors.erreur.withValues(alpha: 0.6)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            titre,
            style: const TextStyle(
              fontSize: 13.5,
              fontWeight: FontWeight.w700,
              color: AppColors.erreur,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            message,
            style: const TextStyle(fontSize: 13.5, color: AppColors.erreur),
          ),
        ],
      ),
    );
  }
}
