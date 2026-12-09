const _jours = [
  'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche',
];
const _mois = [
  'janvier', 'février', 'mars', 'avril', 'mai', 'juin',
  'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre',
];
const _moisCourt = [
  'janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin',
  'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.',
];

/// La date sans l'heure.
DateTime dateSeule(DateTime d) => DateTime(d.year, d.month, d.day);

DateTime ajouterJours(DateTime d, int n) => DateTime(d.year, d.month, d.day + n);

/// Nombre de jours entre deux dates (b - a).
int joursEntre(DateTime a, DateTime b) => DateTime.utc(b.year, b.month, b.day)
    .difference(DateTime.utc(a.year, a.month, a.day))
    .inDays;

/// Clé de stockage, ex. « 2026-11-03 ».
String cleDate(DateTime d) =>
    '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

/// Ex. « Vendredi 20 novembre 2026 »
String dateLongue(DateTime d) {
  final jour = d.day == 1 ? '1er' : '${d.day}';
  return '${_jours[d.weekday - 1]} $jour ${_mois[d.month - 1]} ${d.year}';
}

/// Ex. « 03 novembre 2026 »
String dateComplete(DateTime d) =>
    '${d.day.toString().padLeft(2, '0')} ${_mois[d.month - 1]} ${d.year}';

/// Ex. « 12/09/2026 »
String dateNumerique(DateTime d) =>
    '${d.day.toString().padLeft(2, '0')}/${d.month.toString().padLeft(2, '0')}/${d.year}';

/// Ex. « Novembre 2026 »
String moisAnnee(DateTime d) {
  final m = _mois[d.month - 1];
  return '${m[0].toUpperCase()}${m.substring(1)} ${d.year}';
}

/// Ex. « 20 nov. »
String jourMoisCourt(DateTime d) =>
    '${d.day == 1 ? '1er' : '${d.day}'} ${_moisCourt[d.month - 1]}';

/// Ex. « 8 – 12 déc. » ou « 28 nov. – 2 déc. »
String plageCourte(DateTime a, DateTime b) {
  String jour(DateTime d) => d.day == 1 ? '1er' : '${d.day}';
  if (a.month == b.month && a.year == b.year) {
    return '${jour(a)} – ${jour(b)} ${_moisCourt[b.month - 1]}';
  }
  return '${jourMoisCourt(a)} – ${jourMoisCourt(b)}';
}

/// Ex. « 03 – 07 novembre 2026 » ou « 28 octobre – 02 novembre 2026 »
String plageLongue(DateTime a, DateTime b) {
  String j(DateTime d) => d.day.toString().padLeft(2, '0');
  if (a.year == b.year && a.month == b.month) {
    return '${j(a)} – ${j(b)} ${_mois[b.month - 1]} ${b.year}';
  }
  if (a.year == b.year) {
    return '${j(a)} ${_mois[a.month - 1]} – ${j(b)} ${_mois[b.month - 1]} ${b.year}';
  }
  return '${dateComplete(a)} – ${dateComplete(b)}';
}
