import 'package:flutter/material.dart';
import 'package:mon_cycle/theme/app_theme.dart';

/// Petit lien rose en gras (« Mot de passe oublié ? », « S'inscrire »…).
class LienTexte extends StatelessWidget {
  final String texte;
  final VoidCallback onTap;
  const LienTexte(this.texte, {super.key, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return TextButton(
      onPressed: onTap,
      style: TextButton.styleFrom(
        foregroundColor: AppColors.primary,
        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 6),
        minimumSize: Size.zero,
        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
        textStyle: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700),
      ),
      child: Text(texte),
    );
  }
}
