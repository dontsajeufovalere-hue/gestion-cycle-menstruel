import 'package:flutter/material.dart';
import 'package:mon_cycle/theme/app_theme.dart';

class PlaceholderScreen extends StatelessWidget {
  final String titre;
  const PlaceholderScreen(this.titre, {super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(titre)),
      body: Center(
        child: Text(
          'Écran « $titre » à construire',
          style: const TextStyle(color: AppColors.muted),
        ),
      ),
    );
  }
}
