import 'package:mon_cycle/models/article.dart';

/// Les articles sont ajoutés par le super administrateur : tant qu'il n'en a
/// pas publié, la liste est vide.
/// Plus tard, cette classe chargera les contenus depuis l'API (module éducation).
class ArticlesRepository {
  /// true : affiche les 3 articles d'exemple de la maquette.
  /// false : aucun article, comme au premier lancement.
  static const bool articlesExemple = false;

  static const categories = [
    'Tout', 'Cycle', 'Hygiène', 'Nutrition', 'SOPK', 'Génétique', 'Sommeil',
  ];

  static const _texteExemple =
      "Contenu d'exemple. Le texte complet de cet article sera chargé depuis le serveur lorsque l'application sera connectée à l'API.\n\nCes informations sont données à titre indicatif et ne remplacent pas l'avis d'un professionnel de santé.";

  static final List<Article> _exemples = [
    Article(
      id: '1',
      categorie: 'Cycle',
      titre: 'Comprendre les phases du cycle',
      source: 'OMS',
      misAJour: DateTime(2026, 9, 12),
      contenu: _texteExemple,
    ),
    Article(
      id: '2',
      categorie: 'Hygiène',
      titre: 'Hygiène menstruelle : les bons gestes',
      source: 'UNICEF',
      misAJour: DateTime(2026, 8, 3),
      contenu: _texteExemple,
    ),
    Article(
      id: '3',
      categorie: 'SOPK',
      titre: 'SOPK : comprendre le syndrome et le cycle',
      source: 'Source médicale',
      misAJour: DateTime(2026, 6, 20),
      contenu: _texteExemple,
    ),
  ];

  Future<List<Article>> lister() async => articlesExemple ? _exemples : [];

  Future<Article?> trouver(String id) async {
    for (final a in await lister()) {
      if (a.id == id) return a;
    }
    return null;
  }
}
