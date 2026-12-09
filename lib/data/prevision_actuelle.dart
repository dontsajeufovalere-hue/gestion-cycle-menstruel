import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/data/profil_store.dart';
import 'package:mon_cycle/logic/cycle_calculs.dart';

/// L'estimation du prochain cycle, d'après les règles enregistrées et le profil.
Prevision? previsionActuelle() {
  final profil = ProfilStore.instance;
  return calculerPrevision(
    CycleStore.instance.regles,
    dureeCycleProfil: profil.dureeCycle,
    dureeReglesProfil: profil.dureeRegles,
    sopk: profil.sopkSuivi,
  );
}
