import 'package:mon_cycle/utils/dates.dart';

/// Une période de règles enregistrée.
class Regles {
  final DateTime debut;
  final DateTime? fin; // null = règles toujours en cours
  final String flux;
  final String commentaire;

  const Regles({
    required this.debut,
    this.fin,
    this.flux = 'Moyen',
    this.commentaire = '',
  });

  Map<String, dynamic> toJson() => {
        'debut': cleDate(debut),
        'fin': fin == null ? null : cleDate(fin!),
        'flux': flux,
        'commentaire': commentaire,
      };

  factory Regles.fromJson(Map<String, dynamic> j) => Regles(
        debut: DateTime.parse(j['debut'] as String),
        fin: j['fin'] == null ? null : DateTime.parse(j['fin'] as String),
        flux: (j['flux'] as String?) ?? 'Moyen',
        commentaire: (j['commentaire'] as String?) ?? '',
      );
}

/// Symptômes et humeurs d'un jour.
class EntreeJour {
  final Set<String> symptomes;
  final String? intensiteDouleurs;
  final Set<String> humeurs;
  final String commentaire;

  const EntreeJour({
    required this.symptomes,
    this.intensiteDouleurs,
    required this.humeurs,
    this.commentaire = '',
  });

  bool get estVide => symptomes.isEmpty && humeurs.isEmpty && commentaire.isEmpty;

  Map<String, dynamic> toJson() => {
        'symptomes': symptomes.toList(),
        'intensite': intensiteDouleurs,
        'humeurs': humeurs.toList(),
        'commentaire': commentaire,
      };

  factory EntreeJour.fromJson(Map<String, dynamic> j) => EntreeJour(
        symptomes: {...(j['symptomes'] as List).cast<String>()},
        intensiteDouleurs: j['intensite'] as String?,
        humeurs: {...(j['humeurs'] as List).cast<String>()},
        commentaire: (j['commentaire'] as String?) ?? '',
      );
}
