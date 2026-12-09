import 'package:flutter/material.dart';
import 'package:mon_cycle/theme/app_theme.dart';

/// Champ de saisie tout arrondi (recherche, question à l'assistant).
class ChampPilule extends StatelessWidget {
  final TextEditingController controller;
  final String hint;
  final ValueChanged<String>? onSubmitted;
  final TextInputAction? action;

  const ChampPilule({
    super.key,
    required this.controller,
    required this.hint,
    this.onSubmitted,
    this.action,
  });

  OutlineInputBorder _bord([Color couleur = AppColors.line, double largeur = 1]) =>
      OutlineInputBorder(
        borderRadius: BorderRadius.circular(999),
        borderSide: BorderSide(color: couleur, width: largeur),
      );

  @override
  Widget build(BuildContext context) {
    return TextField(
      controller: controller,
      textInputAction: action,
      onSubmitted: onSubmitted,
      style: const TextStyle(fontSize: 14.5),
      decoration: InputDecoration(
        hintText: hint,
        hintStyle: const TextStyle(color: AppColors.muted, fontSize: 14.5),
        contentPadding: const EdgeInsets.symmetric(horizontal: 22, vertical: 16),
        border: _bord(),
        enabledBorder: _bord(),
        focusedBorder: _bord(AppColors.primary, 2),
      ),
    );
  }
}
