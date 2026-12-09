import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/theme/app_theme.dart';

/// « + Mes règles » et « + Symptômes ».
class BoutonsActions extends StatelessWidget {
  final DateTime? dateSymptomes; // null = aujourd'hui
  const BoutonsActions({super.key, this.dateSymptomes});

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: FilledButton(
            onPressed: () => context.push('/regles'),
            child: const Text('+ Mes règles', style: TextStyle(fontSize: 15)),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: OutlinedButton(
            onPressed: () => context.push('/symptomes', extra: dateSymptomes),
            style: OutlinedButton.styleFrom(
              foregroundColor: AppColors.primary,
              backgroundColor: Colors.white,
              side: const BorderSide(color: AppColors.primary),
              minimumSize: const Size(0, 52),
              shape: const StadiumBorder(),
              textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
            ),
            child: const Text('+ Symptômes'),
          ),
        ),
      ],
    );
  }
}
