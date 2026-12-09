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

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nom = TextEditingController();
  final _email = TextEditingController();
  final _mdp = TextEditingController();
  bool _accepte = false;
  bool _erreurCase = false;

  @override
  void dispose() {
    _nom.dispose();
    _email.dispose();
    _mdp.dispose();
    super.dispose();
  }

  void _retour() {
    if (context.canPop()) {
      context.pop();
    } else {
      context.go('/connexion');
    }
  }

  Future<void> _creerCompte() async {
    final formulaireValide = _formKey.currentState!.validate();
    setState(() => _erreurCase = !_accepte);
    // Provisoire : pas encore d'appel à l'API, on va directement à l'accueil.
    if (formulaireValide && _accepte) {
      final nom = _nom.text.trim();
      final email = _email.text.trim();
      await ComptesLocaux.enregistrer(email, nom);
      Session.nom = nom;
      Session.email = email;
      await CycleStore.instance.ouvrirSession(email);
      await ProfilStore.instance.ouvrirSession(email);
      AssistantStore.instance.reinitialiser();
      if (!mounted) return;
      context.go('/');
    }
  }

  @override
  Widget build(BuildContext context) {
    return AuthPage(
      child: Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                IconButton(
                  onPressed: _retour,
                  icon: const Icon(Icons.arrow_back, color: AppColors.titre),
                  tooltip: 'Retour',
                ),
                const SizedBox(width: 4),
                const Text(
                  'Créer un compte',
                  style: TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.w800,
                    color: AppColors.titre,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            ChampTexte(label: 'Nom ou pseudonyme', controller: _nom),
            const SizedBox(height: 12),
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
              validateur: validerNouveauMotDePasse,
            ),
            const SizedBox(height: 18),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Checkbox(
                  value: _accepte,
                  onChanged: (v) => setState(() {
                    _accepte = v ?? false;
                    if (_accepte) _erreurCase = false;
                  }),
                ),
                const SizedBox(width: 4),
                const Expanded(
                  child: Padding(
                    padding: EdgeInsets.only(top: 12),
                    child: Text(
                      "J'accepte la politique de confidentialité et le traitement de mes données de santé.",
                      style: TextStyle(fontSize: 12.5, height: 1.4),
                    ),
                  ),
                ),
              ],
            ),
            if (_erreurCase)
              const Padding(
                padding: EdgeInsets.only(left: 12, top: 2),
                child: Text(
                  'Vous devez accepter pour créer un compte.',
                  style: TextStyle(color: AppColors.danger, fontSize: 12),
                ),
              ),
            const SizedBox(height: 14),
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppColors.lavande,
                borderRadius: BorderRadius.circular(12),
              ),
              child: const Text(
                'Vos données de cycle sont facultatives et vous pouvez les supprimer à tout moment.',
                style: TextStyle(
                  fontSize: 12,
                  height: 1.4,
                  color: AppColors.titre,
                ),
              ),
            ),
            const SizedBox(height: 22),
            FilledButton(
              onPressed: _creerCompte,
              child: const Text('Créer mon compte'),
            ),
          ],
        ),
      ),
    );
  }
}
