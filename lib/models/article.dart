import 'package:mon_cycle/utils/dates.dart';

class Article {
  final String id;
  final String categorie;
  final String titre;
  final String source;
  final DateTime misAJour;
  final String contenu;

  const Article({
    required this.id,
    required this.categorie,
    required this.titre,
    required this.source,
    required this.misAJour,
    required this.contenu,
  });

  String get ligneSource => '$source · mis à jour le ${dateNumerique(misAJour)}';
}
