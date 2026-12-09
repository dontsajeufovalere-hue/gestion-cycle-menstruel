import 'package:flutter/material.dart';
import 'package:mon_cycle/theme/app_theme.dart';

/// Cadre commun des écrans de connexion, inscription et mot de passe oublié.
class AuthPage extends StatelessWidget {
  final Widget child;
  const AuthPage({super.key, required this.child});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 560),
            child: SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
              child: child,
            ),
          ),
        ),
      ),
    );
  }
}
