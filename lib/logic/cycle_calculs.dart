import 'package:mon_cycle/models/regles.dart';
import 'package:mon_cycle/utils/dates.dart';

/// Estimation du prochain cycle.
/// SIMULATION côté application : avec l'API, c'est le serveur qui calcule.
class Prevision {
  final DateTime debutEstime;
  final DateTime finEstimee;
  final List<DateTime> joursOvulation;
  final int dureeCycle;
  final int dureeRegles;

  const Prevision({
    required this.debutEstime,
    required this.finEstimee,
    required this.joursOvulation,
    required this.dureeCycle,
    required this.dureeRegles,
  });
}

int _moyenneArrondie(num somme, int nombre) => (somme / nombre + 0.5).floor();

/// null tant qu'aucune règle n'est enregistrée.
///
/// Les durées du profil ne servent qu'avant le premier cycle réel.
/// Avec un suivi SOPK actif, l'estimation est donnée sous forme de fenêtre.
Prevision? calculerPrevision(
  List<Regles> regles, {
  int dureeCycleProfil = 28,
  int dureeReglesProfil = 5,
  bool sopk = false,
}) {
  if (regles.isEmpty) return null;
  final tri = [...regles]..sort((a, b) => a.debut.compareTo(b.debut));

  // Cycles réels : écarts entre deux débuts de règles successifs.
  final intervalles = [
    for (var i = 1; i < tri.length; i++) joursEntre(tri[i - 1].debut, tri[i].debut),
  ];
  var dureeCycle = dureeCycleProfil;
  if (intervalles.isNotEmpty) {
    dureeCycle = _moyenneArrondie(
      intervalles.reduce((a, b) => a + b),
      intervalles.length,
    ).clamp(15, 90).toInt();
  }

  // Durée des règles : moyenne des règles terminées, sinon valeur du profil.
  final durees = [
    for (final r in tri)
      if (r.fin != null) joursEntre(r.debut, r.fin!) + 1,
  ];
  final dureeRegles = durees.isEmpty
      ? dureeReglesProfil
      : _moyenneArrondie(durees.reduce((a, b) => a + b), durees.length);

  final dernier = tri.last.debut;
  final debutBase = ajouterJours(dernier, dureeCycle);
  var debut = debutBase;
  var fin = ajouterJours(debut, dureeRegles - 1);

  if (sopk) {
    if (intervalles.length >= 2) {
      final plusCourt = intervalles.reduce((a, b) => a < b ? a : b);
      final plusLong = intervalles.reduce((a, b) => a > b ? a : b);
      debut = ajouterJours(dernier, plusCourt);
      fin = ajouterJours(dernier, plusLong);
    } else {
      debut = ajouterJours(debutBase, -3);
      fin = ajouterJours(debutBase, 3);
    }
  }

  final ovulation = ajouterJours(debutBase, -14);

  return Prevision(
    debutEstime: debut,
    finEstimee: fin,
    joursOvulation: [for (var i = -2; i <= 2; i++) ajouterJours(ovulation, i)],
    dureeCycle: dureeCycle,
    dureeRegles: dureeRegles,
  );
}

enum TypeJour { aucun, regles, ovulation, reglesEstimees }

TypeJour typeDuJour(
  DateTime jour,
  List<Regles> regles,
  Prevision? prevision,
  DateTime aujourdhui,
) {
  final j = dateSeule(jour);
  for (final r in regles) {
    final fin = r.fin ?? aujourdhui;
    if (!j.isBefore(r.debut) && !j.isAfter(fin)) return TypeJour.regles;
  }
  if (prevision != null) {
    if (!j.isBefore(prevision.debutEstime) && !j.isAfter(prevision.finEstimee)) {
      return TypeJour.reglesEstimees;
    }
    if (prevision.joursOvulation.contains(j)) return TypeJour.ovulation;
  }
  return TypeJour.aucun;
}

/// Numéro du jour dans le cycle en cours (1 = premier jour des règles).
int? jourDuCycle(List<Regles> regles, DateTime jour) {
  Regles? courant;
  for (final r in regles) {
    if (!r.debut.isAfter(jour)) courant = r;
  }
  if (courant == null) return null;
  return joursEntre(courant.debut, jour) + 1;
}
