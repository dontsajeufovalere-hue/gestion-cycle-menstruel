import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/data/articles_repository.dart';
import 'package:mon_cycle/models/article.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/widgets/champ_pilule.dart';
import 'package:mon_cycle/widgets/pastille_choix.dart';

/// Onglet « Savoir » : la page « Apprendre ».
class SavoirScreen extends StatefulWidget {
  const SavoirScreen({super.key});

  @override
  State<SavoirScreen> createState() => _SavoirScreenState();
}

class _SavoirScreenState extends State<SavoirScreen> {
  late final Future<List<Article>> _futur;
  final _recherche = TextEditingController();
  String _categorie = 'Tout';

  @override
  void initState() {
    super.initState();
    _futur = ArticlesRepository().lister();
    _recherche.addListener(() => setState(() {}));
  }

  @override
  void dispose() {
    _recherche.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
          children: [
            const Text(
              'Apprendre',
              style: TextStyle(
                fontSize: 26,
                fontWeight: FontWeight.w800,
                color: AppColors.titre,
              ),
            ),
            const SizedBox(height: 14),
            ChampPilule(controller: _recherche, hint: 'Rechercher un article...'),
            const SizedBox(height: 14),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final c in ArticlesRepository.categories)
                  PastilleChoix(
                    label: c,
                    selectionnee: _categorie == c,
                    onTap: () => setState(() => _categorie = c),
                  ),
              ],
            ),
            const SizedBox(height: 16),
            FutureBuilder<List<Article>>(
              future: _futur,
              builder: (context, snapshot) {
                if (snapshot.hasError) {
                  return const Text(
                    'Impossible de charger les articles.',
                    style: TextStyle(color: AppColors.danger),
                  );
                }
                if (!snapshot.hasData) {
                  return const Padding(
                    padding: EdgeInsets.all(24),
                    child: Center(
                      child: CircularProgressIndicator(color: AppColors.primary),
                    ),
                  );
                }
                if (snapshot.data!.isEmpty) return const _AucunContenu();

                final requete = _recherche.text.trim().toLowerCase();
                final visibles = snapshot.data!.where((a) {
                  final bonneCategorie =
                      _categorie == 'Tout' || a.categorie == _categorie;
                  final trouve =
                      requete.isEmpty || a.titre.toLowerCase().contains(requete);
                  return bonneCategorie && trouve;
                }).toList();

                if (visibles.isEmpty) {
                  return const Padding(
                    padding: EdgeInsets.symmetric(vertical: 24),
                    child: Center(
                      child: Text(
                        'Aucun article trouvé.',
                        style: TextStyle(color: AppColors.muted),
                      ),
                    ),
                  );
                }
                return Column(
                  children: [
                    for (final a in visibles)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 12),
                        child: _CarteArticle(
                          article: a,
                          onTap: () => context.push('/savoir/${a.id}'),
                        ),
                      ),
                  ],
                );
              },
            ),
            const SizedBox(height: 4),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppColors.lavande,
                borderRadius: BorderRadius.circular(12),
              ),
              child: const Text(
                "Contenus informatifs : ils ne remplacent pas l'avis d'un professionnel de santé.",
                style: TextStyle(fontSize: 12.5, height: 1.4, color: AppColors.titre),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _CarteArticle extends StatelessWidget {
  final Article article;
  final VoidCallback onTap;
  const _CarteArticle({required this.article, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return InkWell(
      borderRadius: BorderRadius.circular(16),
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: AppColors.line),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            // Vignette : plus tard, l'image de l'article
            Container(
              width: 80,
              height: 84,
              decoration: BoxDecoration(
                color: const Color(0xFFF6B8C8),
                borderRadius: BorderRadius.circular(14),
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    article.categorie.toUpperCase(),
                    style: const TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w800,
                      letterSpacing: 0.5,
                      color: AppColors.primary,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    article.titre,
                    maxLines: 3,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w800,
                      height: 1.25,
                      color: AppColors.titre,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    article.ligneSource,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 11.5, color: AppColors.muted),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Affiché tant que le super administrateur n'a publié aucun article.
class _AucunContenu extends StatelessWidget {
  const _AucunContenu();

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.line),
      ),
      child: const Column(
        children: [
          Icon(Icons.menu_book_outlined, size: 38, color: AppColors.violet),
          SizedBox(height: 12),
          Text(
            'Aucun article pour le moment',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w800,
              color: AppColors.titre,
            ),
          ),
          SizedBox(height: 6),
          Text(
            "Les contenus sont publiés par l'équipe de l'application. Revenez bientôt.",
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 13, height: 1.4, color: AppColors.muted),
          ),
        ],
      ),
    );
  }
}
