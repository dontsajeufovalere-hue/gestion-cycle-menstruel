import 'package:flutter/material.dart';
import 'package:mon_cycle/theme/app_theme.dart';

/// Pastille à choisir : rose quand elle est sélectionnée, blanche sinon.
class PastilleChoix extends StatelessWidget {
  final String label;
  final bool selectionnee;
  final VoidCallback onTap;
  final bool etire; // true : remplit la case de la grille
  final double hauteur;

  const PastilleChoix({
    super.key,
    required this.label,
    required this.selectionnee,
    required this.onTap,
    this.etire = false,
    this.hauteur = 42,
  });

  @override
  Widget build(BuildContext context) {
    final texte = Text(
      label,
      maxLines: 1,
      overflow: TextOverflow.ellipsis,
      style: TextStyle(
        fontSize: 13,
        fontWeight: selectionnee ? FontWeight.w700 : FontWeight.w400,
        color: selectionnee ? Colors.white : AppColors.text,
      ),
    );
    final decoration = BoxDecoration(
      color: selectionnee ? AppColors.primary : Colors.white,
      borderRadius: BorderRadius.circular(999),
      border: Border.all(
        color: selectionnee ? AppColors.primary : AppColors.line,
      ),
    );
    return InkWell(
      borderRadius: BorderRadius.circular(999),
      onTap: onTap,
      child: etire
          ? Container(
              height: hauteur,
              alignment: Alignment.center,
              decoration: decoration,
              child: texte,
            )
          : Container(
              padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 11),
              decoration: decoration,
              child: texte,
            ),
    );
  }
}
