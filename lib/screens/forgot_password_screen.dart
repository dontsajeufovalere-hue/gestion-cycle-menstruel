import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/utils/validateurs.dart';
import 'package:mon_cycle/widgets/auth_page.dart';
import 'package:mon_cycle/widgets/champ_texte.dart';
import 'package:mon_cycle/widgets/lien_texte.dart';

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key});

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  final _formKey = GlobalKey<FormState>();
  final _email = TextEditingController();

  @override
  void dispose() {
    _email.dispose();
    super.dispose();
  }

  void _envoyer() {
    if (!_formKey.currentState!.validate()) return;
    // Provisoire : pas encore d'appel à l'API.
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text(
          "Si un compte existe pour cette adresse, les instructions viennent d'être envoyées.",
        ),
      ),
    );
    context.go('/connexion');
  }

  @override
  Widget build(BuildContext context) {
    return AuthPage(
      child: Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const SizedBox(height: 8),
            const Text(
              'Mot de passe oublié',
              style: TextStyle(
                fontSize: 22,
                fontWeight: FontWeight.w800,
                color: AppColors.titre,
              ),
            ),
            const SizedBox(height: 4),
            const Text(
              'Récupération sécurisée du compte',
              style: TextStyle(fontSize: 12, color: AppColors.muted),
            ),
            const SizedBox(height: 24),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.lavande,
                borderRadius: BorderRadius.circular(16),
              ),
              child: const Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Réinitialiser le mot de passe',
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                      color: AppColors.titre,
                    ),
                  ),
                  SizedBox(height: 8),
                  Text(
                    'Saisis ton adresse e-mail pour recevoir les instructions de réinitialisation.',
                    style: TextStyle(fontSize: 12.5, height: 1.4),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            ChampTexte(
              label: 'Adresse e-mail',
              controller: _email,
              hint: 'exemple@email.com',
              clavier: TextInputType.emailAddress,
              validateur: validerEmail,
            ),
            const SizedBox(height: 20),
            FilledButton(
              onPressed: _envoyer,
              child: const Text('Envoyer les instructions'),
            ),
            const SizedBox(height: 14),
            Center(
              child: LienTexte(
                'Retour à la connexion',
                onTap: () => context.go('/connexion'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
