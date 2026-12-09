import 'package:flutter/material.dart';
import 'package:mon_cycle/theme/app_theme.dart';

/// Petite étiquette arrondie sur fond lavande (« Profil : SOPK »…).
class Pastille extends StatelessWidget {
  final String texte;
  final double tailleTexte;
  const Pastille(this.texte, {super.key, this.tailleTexte = 12});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
      decoration: BoxDecoration(
        color: AppColors.lavande,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        texte,
        style: TextStyle(
          fontSize: tailleTexte,
          fontWeight: FontWeight.w600,
          color: AppColors.titre,
        ),
      ),
    );
  }
}
