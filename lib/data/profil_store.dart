import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:mon_cycle/utils/dates.dart';

/// SIMULATION du profil, tant que l'API n'est pas branchée
/// (routes /profil/ et /sopk/ du backend).
class ProfilStore extends ChangeNotifier {
  ProfilStore._();
  static final ProfilStore instance = ProfilStore._();

  String _email = '';

  // Paramètres du cycle (profil : 15 à 90 jours et 1 à 15 jours)
  int dureeCycle = 28;
  int dureeRegles = 5;

  // Situation de santé
  bool sopkDeclare = false;
  bool sopkActif = false;
  DateTime? sopkDate;
  bool maladieGenetique = false;

  // Confidentialité
  bool partageIA = false;
  bool modeConfidentialite = true;

  // Rappels
  bool rappelRegles = true;
  bool rappelSaisie = true;
  bool contenuVerrouille = false;
  String heureRappel = '09:00';

  /// Le suivi SOPK est déclaré et actif (pas en pause).
  bool get sopkSuivi => sopkDeclare && sopkActif;

  String get _cle => 'profil_${_email.toLowerCase()}';

  void _defauts() {
    dureeCycle = 28;
    dureeRegles = 5;
    sopkDeclare = false;
    sopkActif = false;
    sopkDate = null;
    maladieGenetique = false;
    partageIA = false;
    modeConfidentialite = true;
    rappelRegles = true;
    rappelSaisie = true;
    contenuVerrouille = false;
    heureRappel = '09:00';
  }

  Map<String, dynamic> toJson() => {
        'dureeCycle': dureeCycle,
        'dureeRegles': dureeRegles,
        'sopkDeclare': sopkDeclare,
        'sopkActif': sopkActif,
        'sopkDate': sopkDate == null ? null : cleDate(sopkDate!),
        'maladieGenetique': maladieGenetique,
        'partageIA': partageIA,
        'modeConfidentialite': modeConfidentialite,
        'rappelRegles': rappelRegles,
        'rappelSaisie': rappelSaisie,
        'contenuVerrouille': contenuVerrouille,
        'heureRappel': heureRappel,
      };

  void _lire(Map<String, dynamic> j) {
    dureeCycle = (j['dureeCycle'] as num?)?.toInt() ?? 28;
    dureeRegles = (j['dureeRegles'] as num?)?.toInt() ?? 5;
    sopkDeclare = (j['sopkDeclare'] as bool?) ?? false;
    sopkActif = (j['sopkActif'] as bool?) ?? false;
    sopkDate = j['sopkDate'] == null ? null : DateTime.parse(j['sopkDate'] as String);
    maladieGenetique = (j['maladieGenetique'] as bool?) ?? false;
    partageIA = (j['partageIA'] as bool?) ?? false;
    modeConfidentialite = (j['modeConfidentialite'] as bool?) ?? true;
    rappelRegles = (j['rappelRegles'] as bool?) ?? true;
    rappelSaisie = (j['rappelSaisie'] as bool?) ?? true;
    contenuVerrouille = (j['contenuVerrouille'] as bool?) ?? false;
    heureRappel = (j['heureRappel'] as String?) ?? '09:00';
  }

  /// À appeler à la connexion et à l'inscription.
  Future<void> ouvrirSession(String email) async {
    _email = email.trim();
    _defauts();
    final prefs = await SharedPreferences.getInstance();
    final texte = prefs.getString(_cle);
    if (texte != null) {
      try {
        _lire(Map<String, dynamic>.from(jsonDecode(texte) as Map));
      } catch (_) {
        _defauts();
      }
    }
    notifyListeners();
  }

  void fermerSession() {
    _email = '';
    _defauts();
    notifyListeners();
  }

  /// Enregistre les valeurs modifiées et prévient les écrans.
  Future<void> enregistrer() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_cle, jsonEncode(toJson()));
    notifyListeners();
  }

  Future<void> supprimer() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_cle);
    _defauts();
    notifyListeners();
  }
}
