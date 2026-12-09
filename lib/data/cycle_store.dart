import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:mon_cycle/models/bien_etre.dart';
import 'package:mon_cycle/models/regles.dart';
import 'package:mon_cycle/utils/dates.dart';

/// SIMULATION de la base de données, tant que l'API n'est pas branchée.
/// Les règles, symptômes et données de bien-être sont gardés sur l'appareil,
/// séparément pour chaque adresse e-mail.
class CycleStore extends ChangeNotifier {
  CycleStore._();
  static final CycleStore instance = CycleStore._();

  String _email = '';
  List<Regles> _regles = [];
  Map<String, EntreeJour> _journal = {};
  Map<String, BienEtre> _bienEtre = {};

  List<Regles> get regles => List.unmodifiable(_regles);
  EntreeJour? entree(DateTime jour) => _journal[cleDate(jour)];
  BienEtre? bienEtre(DateTime jour) => _bienEtre[cleDate(jour)];

  /// Les saisies de symptômes, de la plus récente à la plus ancienne.
  List<MapEntry<DateTime, EntreeJour>> get saisies {
    final liste = [
      for (final e in _journal.entries) MapEntry(DateTime.parse(e.key), e.value),
    ];
    liste.sort((a, b) => b.key.compareTo(a.key));
    return liste;
  }

  String get _cle => 'cycle_${_email.toLowerCase()}';

  /// À appeler à la connexion et à l'inscription.
  Future<void> ouvrirSession(String email) async {
    _email = email.trim();
    _vider();
    final prefs = await SharedPreferences.getInstance();
    final texte = prefs.getString(_cle);
    if (texte != null) {
      try {
        final data = jsonDecode(texte) as Map;
        _regles = [
          for (final r in (data['regles'] as List))
            Regles.fromJson(Map<String, dynamic>.from(r as Map)),
        ]..sort((a, b) => a.debut.compareTo(b.debut));
        _journal = {
          for (final e in (data['journal'] as Map).entries)
            '${e.key}':
                EntreeJour.fromJson(Map<String, dynamic>.from(e.value as Map)),
        };
        final be = data['bienEtre'];
        if (be is Map) {
          _bienEtre = {
            for (final e in be.entries)
              '${e.key}':
                  BienEtre.fromJson(Map<String, dynamic>.from(e.value as Map)),
          };
        }
      } catch (_) {
        // données illisibles : on repart de zéro
        _vider();
      }
    }
    notifyListeners();
  }

  void _vider() {
    _regles = [];
    _journal = {};
    _bienEtre = {};
  }

  /// Déconnexion : on oublie tout en mémoire (les données restent enregistrées).
  void fermerSession() {
    _email = '';
    _vider();
    notifyListeners();
  }

  Future<void> ajouterRegles(Regles r) async {
    _regles = [..._regles, r]..sort((a, b) => a.debut.compareTo(b.debut));
    await _sauvegarder();
    notifyListeners();
  }

  /// Seules les règles les plus récentes peuvent être supprimées.
  Future<void> supprimerDernieresRegles() async {
    if (_regles.isEmpty) return;
    _regles = _regles.sublist(0, _regles.length - 1);
    await _sauvegarder();
    notifyListeners();
  }

  Future<void> enregistrerJour(DateTime jour, EntreeJour e) async {
    if (e.estVide) {
      _journal.remove(cleDate(jour));
    } else {
      _journal[cleDate(jour)] = e;
    }
    await _sauvegarder();
    notifyListeners();
  }

  Future<void> enregistrerBienEtre(DateTime jour, BienEtre b) async {
    if (b.estVide) {
      _bienEtre.remove(cleDate(jour));
    } else {
      _bienEtre[cleDate(jour)] = b;
    }
    await _sauvegarder();
    notifyListeners();
  }

  /// Suppression du compte : toutes les données disparaissent.
  Future<void> supprimerDonnees() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_cle);
    _vider();
    notifyListeners();
  }

  Map<String, dynamic> exporter() => {
        'regles': [for (final r in _regles) r.toJson()],
        'journal': {for (final e in _journal.entries) e.key: e.value.toJson()},
        'bienEtre': {for (final e in _bienEtre.entries) e.key: e.value.toJson()},
      };

  Future<void> _sauvegarder() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_cle, jsonEncode(exporter()));
  }
}
