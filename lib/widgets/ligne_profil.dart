import 'package:flutter/material.dart';
import 'package:mon_cycle/theme/app_theme.dart';

/// Une ligne de la page Profil : un titre, un sous-titre, puis une flèche
/// (ouvre une page) ou un interrupteur.
class LigneProfil extends StatelessWidget {
  final String titre;
  final String? sousTitre;
  final VoidCallback? onTap;
  final Widget? fin;

  const LigneProfil({
    super.key,
    required this.titre,
    this.sousTitre,
    this.onTap,
    this.fin,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Material(
        color: Colors.white,
        clipBehavior: Clip.antiAlias,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(14),
          side: const BorderSide(color: AppColors.line),
        ),
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 13),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        titre,
                        style: const TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.w700,
                          color: AppColors.text,
                        ),
                      ),
                      if (sousTitre != null) ...[
                        const SizedBox(height: 2),
                        Text(
                          sousTitre!,
                          style: const TextStyle(
                            fontSize: 12,
                            color: AppColors.muted,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                if (fin != null)
                  fin!
                else if (onTap != null)
                  const Icon(Icons.chevron_right, color: AppColors.muted),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
