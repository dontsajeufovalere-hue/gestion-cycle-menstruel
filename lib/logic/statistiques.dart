import 'package:mon_cycle/models/regles.dart';
import 'package:mon_cycle/utils/dates.dart';

/// Statistiques sur les cycles réels (une règle suivie d'une autre).
/// SIMULATION : avec l'API, elles viendront de /statistiques/cycles/.
class StatsCycles {
  final List<int> derniersCycles; // les 5 plus récents, du plus ancien au plus récent
  final int nombre;
  final double? moyenne;
  final int? minimum;
  final int? maximum;

  const StatsCycles({
    required this.derniersCycles,
    required this.nombre,
    this.moyenne,
    this.minimum,
    this.maximum,
  });

  int? get ecart => (minimum == null || maximum == null) ? null : maximum! - minimum!;
}

StatsCycles calculerStatsCycles(List<Regles> regles) {
  final tri = [...regles]..sort((a, b) => a.debut.compareTo(b.debut));
  final durees = [
    for (var i = 1; i < tri.length; i++) joursEntre(tri[i - 1].debut, tri[i].debut),
  ];
  if (durees.isEmpty) {
    return const StatsCycles(derniersCycles: [], nombre: 0);
  }
  final somme = durees.reduce((a, b) => a + b);
  // une décimale, la moitié arrondie vers le haut
  final moyenne = ((somme / durees.length) * 10 + 0.5).floor() / 10;
  return StatsCycles(
    derniersCycles: durees.length > 5 ? durees.sublist(durees.length - 5) : durees,
    nombre: durees.length,
    moyenne: moyenne,
    minimum: durees.reduce((a, b) => a < b ? a : b),
    maximum: durees.reduce((a, b) => a > b ? a : b),
  );
}

/// Ex. « 28 j » ou « 27,8 j ».
String formatJours(num valeur) {
  if (valeur == valeur.roundToDouble()) return '${valeur.round()} j';
  return '${valeur.toStringAsFixed(1).replaceAll('.', ',')} j';
}

class FrequenceSymptome {
  final String nom;
  final int jours;
  const FrequenceSymptome(this.nom, this.jours);
}

/// Symptômes du plus fréquent au moins fréquent.
List<FrequenceSymptome> frequenceSymptomes(Iterable<EntreeJour> entrees) {
  final compte = <String, int>{};
  for (final e in entrees) {
    for (final s in e.symptomes) {
      compte[s] = (compte[s] ?? 0) + 1;
    }
  }
  final liste = [for (final e in compte.entries) FrequenceSymptome(e.key, e.value)];
  liste.sort((a, b) {
    final c = b.jours.compareTo(a.jours);
    return c != 0 ? c : a.nom.compareTo(b.nom);
  });
  return liste;
}
