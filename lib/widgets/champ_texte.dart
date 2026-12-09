import 'package:flutter/material.dart';
import 'package:mon_cycle/theme/app_theme.dart';

/// Champ de saisie avec son libellé au-dessus, comme sur les maquettes.
class ChampTexte extends StatelessWidget {
  final String label;
  final TextEditingController controller;
  final String? hint;
  final bool masque;
  final TextInputType? clavier;
  final String? Function(String?)? validateur;

  const ChampTexte({
    super.key,
    required this.label,
    required this.controller,
    this.hint,
    this.masque = false,
    this.clavier,
    this.validateur,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label,
            style: const TextStyle(fontSize: 12, color: AppColors.muted)),
        const SizedBox(height: 6),
        TextFormField(
          controller: controller,
          obscureText: masque,
          enableSuggestions: !masque,
          autocorrect: !masque,
          keyboardType: clavier,
          validator: validateur,
          style: const TextStyle(fontSize: 14.5),
          decoration: InputDecoration(hintText: hint),
        ),
      ],
    );
  }
}
