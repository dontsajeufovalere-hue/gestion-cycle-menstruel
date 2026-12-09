class ArticleDuJour {
  final String titre;
  final String source;
  const ArticleDuJour({required this.titre, required this.source});
}

/// Les informations de cycle. Absentes tant que rien n'est enregistré.
class CycleInfo {
  final int jourDuCycle;
  final String phase;
  final String prochainesRegles;
  const CycleInfo({
    required this.jourDuCycle,
    required this.phase,
    required this.prochainesRegles,
  });
}

/// Tout ce que l'écran d'accueil affiche.
class AccueilInfo {
  final String nom;
  final DateTime date;
  final bool profilSopk;
  final CycleInfo? cycle; // null = aucune règle enregistrée
  final String? avertissement;
  final ArticleDuJour? article;

  const AccueilInfo({
    required this.nom,
    required this.date,
    required this.profilSopk,
    this.cycle,
    this.avertissement,
    this.article,
  });
}
