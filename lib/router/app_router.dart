import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/screens/article_screen.dart';
import 'package:mon_cycle/screens/assistant_screen.dart';
import 'package:mon_cycle/screens/bien_etre_screen.dart';
import 'package:mon_cycle/screens/calendar_screen.dart';
import 'package:mon_cycle/screens/forgot_password_screen.dart';
import 'package:mon_cycle/screens/historique_regles_screen.dart';
import 'package:mon_cycle/screens/historique_symptomes_screen.dart';
import 'package:mon_cycle/screens/home_screen.dart';
import 'package:mon_cycle/screens/login_screen.dart';
import 'package:mon_cycle/screens/parametres_cycle_screen.dart';
import 'package:mon_cycle/screens/profil_screen.dart';
import 'package:mon_cycle/screens/rappels_screen.dart';
import 'package:mon_cycle/screens/regles_screen.dart';
import 'package:mon_cycle/screens/register_screen.dart';
import 'package:mon_cycle/screens/savoir_screen.dart';
import 'package:mon_cycle/screens/situation_sante_screen.dart';
import 'package:mon_cycle/screens/statistiques_screen.dart';
import 'package:mon_cycle/screens/symptomes_screen.dart';
import 'package:mon_cycle/screens/welcome_screen.dart';
import 'package:mon_cycle/widgets/app_shell.dart';

Page<void> _onglet(Widget ecran) => NoTransitionPage(child: ecran);

final appRouter = GoRouter(
  initialLocation: '/bienvenue',
  routes: [
    // ---- Écrans en plein écran (sans barre de navigation)
    GoRoute(path: '/bienvenue', builder: (c, s) => const WelcomeScreen()),
    GoRoute(path: '/connexion', builder: (c, s) => const LoginScreen()),
    GoRoute(path: '/inscription', builder: (c, s) => const RegisterScreen()),
    GoRoute(
      path: '/mot-de-passe-oublie',
      builder: (c, s) => const ForgotPasswordScreen(),
    ),
    GoRoute(path: '/regles', builder: (c, s) => const ReglesScreen()),
    GoRoute(
      path: '/symptomes',
      builder: (c, s) => SymptomesScreen(date: s.extra as DateTime?),
    ),
    GoRoute(path: '/rappels', builder: (c, s) => const RappelsScreen()),
    GoRoute(path: '/bien-etre', builder: (c, s) => const BienEtreScreen()),
    GoRoute(
      path: '/parametres-cycle',
      builder: (c, s) => const ParametresCycleScreen(),
    ),
    GoRoute(
      path: '/situation-sante',
      builder: (c, s) => const SituationSanteScreen(),
    ),

    // ---- Écrans avec la barre de navigation du bas
    ShellRoute(
      builder: (context, state, child) => AppShell(child: child),
      routes: [
        GoRoute(path: '/', pageBuilder: (c, s) => _onglet(const HomeScreen())),
        GoRoute(
          path: '/calendrier',
          pageBuilder: (c, s) => _onglet(const CalendarScreen()),
        ),
        GoRoute(
          path: '/assistant',
          pageBuilder: (c, s) => _onglet(const AssistantScreen()),
        ),
        GoRoute(
          path: '/savoir',
          pageBuilder: (c, s) => _onglet(const SavoirScreen()),
          routes: [
            GoRoute(
              path: ':id',
              builder: (c, s) => ArticleScreen(id: s.pathParameters['id']!),
            ),
          ],
        ),
        GoRoute(
          path: '/profil',
          pageBuilder: (c, s) => _onglet(const ProfilScreen()),
          routes: [
            GoRoute(
              path: 'historique-regles',
              builder: (c, s) => const HistoriqueReglesScreen(),
            ),
            GoRoute(
              path: 'historique-symptomes',
              builder: (c, s) => const HistoriqueSymptomesScreen(),
            ),
            GoRoute(
              path: 'statistiques',
              builder: (c, s) => const StatistiquesScreen(),
            ),
          ],
        ),
      ],
    ),
  ],
);
