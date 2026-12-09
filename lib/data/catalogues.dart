/// Listes proposées pour la saisie. Plus tard, elles viendront de l'API
/// (catalogues gérés par le super administrateur).
const symptomesCommuns = [
  'Douleurs abdo.', 'Maux de tête', 'Fatigue', 'Dos / lombaires',
  'Ballonnements', 'Nausées', 'Sensib. des seins',
];

/// Proposés seulement aux personnes qui ont déclaré un suivi SOPK.
const symptomesSopk = ['Acné', 'Pilosité', 'Chute de cheveux', 'Prise de poids'];

const humeursListe = [
  'Heureuse', 'Triste', 'Stressée', 'Irritable', 'Anxieuse', 'Calme',
];

String nomLong(String symptome) =>
    symptome == 'Douleurs abdo.' ? 'Douleurs abdominales' : symptome;
