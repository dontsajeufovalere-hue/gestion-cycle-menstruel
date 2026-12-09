import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/data/assistant_store.dart';
import 'package:mon_cycle/data/comptes_locaux.dart';
import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/data/profil_store.dart';
import 'package:mon_cycle/data/session.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/utils/validateurs.dart';
import 'package:mon_cycle/widgets/auth_page.dart';
import 'package:mon_cycle/widgets/champ_texte.dart';
import 'package:mon_cycle/widgets/fleur_logo.dart';
import 'package:mon_cycle/widgets/lien_texte.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _email = TextEditingController();
  final _mdp = TextEditingController();

  @override
  void dispose() {
    _email.dispose();
    _mdp.dispose();
    super.dispose();
  }

  Future<void> _seConnecter() async {
    // Provisoire : pas encore d'appel à l'API, on va directement à l'accueil.
    if (!_formKey.currentState!.validate()) return;
    final email = _email.text.trim();
    // Simulation : on retrouve le nom donné à l'inscription avec cet e-mail.
    Session.email = email;
    Session.nom = await ComptesLocaux.nomPour(email) ?? '';
    await CycleStore.instance.ouvrirSession(email);
    await ProfilStore.instance.ouvrirSession(email);
    AssistantStore.instance.reinitialiser();
    if (!mounted) return;
    context.go('/');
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
            const Center(child: FleurLogo(taille: 90)),
            const SizedBox(height: 14),
            const Text(
              'Bon retour',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 26,
                fontWeight: FontWeight.w800,
                color: AppColors.titre,
              ),
            ),
            const SizedBox(height: 24),
            ChampTexte(
              label: 'Adresse e-mail',
              controller: _email,
              clavier: TextInputType.emailAddress,
              validateur: validerEmail,
            ),
            const SizedBox(height: 12),
            ChampTexte(
              label: 'Mot de passe',
              controller: _mdp,
              masque: true,
              validateur: validerMotDePasseConnexion,
            ),
            const SizedBox(height: 4),
            Align(
              alignment: Alignment.centerRight,
              child: LienTexte(
                'Mot de passe oublié ?',
                onTap: () => context.push('/mot-de-passe-oublie'),
              ),
            ),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: _seConnecter,
              child: const Text('Se connecter'),
            ),
            const SizedBox(height: 22),
            Center(
              child: LienTexte(
                "Pas encore de compte ? S'inscrire",
                onTap: () => context.push('/inscription'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
