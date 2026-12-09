import 'package:flutter/material.dart';
import 'package:mon_cycle/data/articles_repository.dart';
import 'package:mon_cycle/models/article.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/widgets/auth_page.dart';
import 'package:mon_cycle/widgets/entete_retour.dart';

/// Lecture d'un article.
class ArticleScreen extends StatelessWidget {
  final String id;
  const ArticleScreen({super.key, required this.id});

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<Article?>(
      future: ArticlesRepository().trouver(id),
      builder: (context, snapshot) {
        final article = snapshot.data;
        return AuthPage(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const EnteteRetour('Apprendre', retourVers: '/savoir'),
              const SizedBox(height: 12),
              if (snapshot.connectionState != ConnectionState.done)
                const Padding(
                  padding: EdgeInsets.all(32),
                  child: Center(
                    child: CircularProgressIndicator(color: AppColors.primary),
                  ),
                )
              else if (article == null)
                const Padding(
                  padding: EdgeInsets.all(24),
                  child: Text(
                    'Article introuvable.',
                    style: TextStyle(color: AppColors.muted),
                  ),
                )
              else ...[
                Container(
                  height: 160,
                  decoration: BoxDecoration(
                    color: const Color(0xFFF6B8C8),
                    borderRadius: BorderRadius.circular(16),
                  ),
                ),
                const SizedBox(height: 16),
                Text(
                  article.categorie.toUpperCase(),
                  style: const TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w800,
                    letterSpacing: 0.5,
                    color: AppColors.primary,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  article.titre,
                  style: const TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.w800,
                    height: 1.25,
                    color: AppColors.titre,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  article.ligneSource,
                  style: const TextStyle(fontSize: 12.5, color: AppColors.muted),
                ),
                const SizedBox(height: 18),
                Text(
                  article.contenu,
                  style: const TextStyle(fontSize: 15, height: 1.55),
                ),
                const SizedBox(height: 18),
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: AppColors.lavande,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Text(
                    "Contenus informatifs : ils ne remplacent pas l'avis d'un professionnel de santé.",
                    style: TextStyle(
                      fontSize: 12.5,
                      height: 1.4,
                      color: AppColors.titre,
                    ),
                  ),
                ),
              ],
            ],
          ),
        );
      },
    );
  }
}
