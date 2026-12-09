import 'package:flutter/material.dart';
import 'package:mon_cycle/theme/app_theme.dart';

/// Choix entre quelques options dans une barre lavande (Mois / Jour,
/// Faible / Modérée / Forte).
class SelecteurSegments extends StatelessWidget {
  final List<String> options;
  final int selection;
  final ValueChanged<int> onChanged;
  final bool selectionRose;

  const SelecteurSegments({
    super.key,
    required this.options,
    required this.selection,
    required this.onChanged,
    this.selectionRose = false,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(4),
      decoration: BoxDecoration(
        color: AppColors.lavande,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Row(
        children: [
          for (var i = 0; i < options.length; i++)
            Expanded(
              child: GestureDetector(
                behavior: HitTestBehavior.opaque,
                onTap: () => onChanged(i),
                child: Container(
                  height: 38,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: i == selection
                        ? (selectionRose ? AppColors.primary : Colors.white)
                        : Colors.transparent,
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    options[i],
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight:
                          i == selection ? FontWeight.w700 : FontWeight.w500,
                      color: i == selection
                          ? (selectionRose ? Colors.white : AppColors.titre)
                          : AppColors.muted,
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
