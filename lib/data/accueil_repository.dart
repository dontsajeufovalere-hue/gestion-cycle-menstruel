import 'package:mon_cycle/data/articles_repository.dart';
import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/data/prevision_actuelle.dart';
import 'package:mon_cycle/data/profil_store.dart';
import 'package:mon_cycle/data/session.dart';
import 'package:mon_cycle/logic/cycle_calculs.dart';
import 'package:mon_cycle/models/accueil_info.dart';
import 'package:mon_cycle/models/regles.dart';
import 'package:mon_cycle/utils/dates.dart';

/// Prépare ce que l'accueil affiche, à partir des règles enregistrées.
/// Plus tard, cette classe appellera l'API (profil, prédiction, contenus)
/// et l'écran d'accueil n'aura pas à changer.
class AccueilRepository {
  /// true : des données d'exemple, pour voir l'accueil complet de la maquette.
  static const bool donneesExemple = false;

  Future<AccueilInfo> charger() async {
    if (donneesExemple) return _exemple();
    return _depuisLesDonnees();
  }

  Future<AccueilInfo> _depuisLesDonnees() async {
    final regles = CycleStore.instance.regles;
    final aujourdhui = dateSeule(DateTime.now());
    final prevision = previsionActuelle();
    final sopk = ProfilStore.instance.sopkSuivi;

    CycleInfo? cycle;
    if (prevision != null) {
      final jour = jourDuCycle(regles, aujourdhui) ?? 1;
      cycle = CycleInfo(
        jourDuCycle: jour,
        phase: _phase(regles.last, prevision, aujourdhui),
        prochainesRegles: plageCourte(prevision.debutEstime, prevision.finEstimee) +
            (sopk ? ' (fenêtre estimée)' : ''),
      );
    }

    // « À lire aujourd'hui » : l'article le plus récent, s'il y en a un.
    final articles = await ArticlesRepository().lister();
    final aLire = articles.isEmpty
        ? null
        : ArticleDuJour(
            titre: articles.first.titre,
            source: articles.first.ligneSource,
          );

    return AccueilInfo(
      nom: Session.nom,
      date: DateTime.now(),
      profilSopk: sopk,
      cycle: cycle,
      avertissement: sopk
          ? "Cycle irrégulier (SOPK) : estimation sous forme de fenêtre, pas de date exacte. Ce n'est pas un avis médical."
          : null,
      article: aLire,
    );
  }

  String _phase(Regles dernier, Prevision p, DateTime aujourdhui) {
    final enCours = dernier.fin == null || !aujourdhui.isAfter(dernier.fin!);
    if (enCours) return 'Phase menstruelle';
    if (p.joursOvulation.contains(aujourdhui)) return "Phase d'ovulation (estimée)";
    if (aujourdhui.isBefore(p.joursOvulation.first)) {
      return 'Phase folliculaire (estimée)';
    }
    return 'Phase lutéale (estimée)';
  }

  AccueilInfo _exemple() => AccueilInfo(
        nom: Session.nom.isEmpty ? 'Aïcha' : Session.nom,
        date: DateTime(2026, 11, 20),
        profilSopk: true,
        cycle: const CycleInfo(
          jourDuCycle: 18,
          phase: 'Phase lutéale (estimée)',
          prochainesRegles: '1er – 8 déc. (fenêtre estimée)',
        ),
        avertissement:
            "Cycle irrégulier (SOPK) : estimation sous forme de fenêtre, pas de date exacte. Ce n'est pas un avis médical.",
        article: const ArticleDuJour(
          titre: 'Comprendre la phase lutéale',
          source: 'Source : OMS · mis à jour le 12/09/2026',
        ),
      );
}
