import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';

/// SIMULATION tant que l'API n'est pas branchée : mémorise sur l'appareil le
/// nom choisi à l'inscription, pour le retrouver à la connexion.
/// Cette classe disparaîtra : le nom viendra du profil renvoyé par l'API.
class ComptesLocaux {
  static const _cle = 'comptes_locaux';

  static Future<Map<String, String>> _lire() async {
    final prefs = await SharedPreferences.getInstance();
    final texte = prefs.getString(_cle);
    if (texte == null) return {};
    return Map<String, String>.from(jsonDecode(texte) as Map);
  }

  static Future<void> enregistrer(String email, String nom) async {
    final comptes = await _lire();
    comptes[email.trim().toLowerCase()] = nom;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_cle, jsonEncode(comptes));
  }

  static Future<String?> nomPour(String email) async {
    final comptes = await _lire();
    return comptes[email.trim().toLowerCase()];
  }

  static Future<void> supprimer(String email) async {
    final comptes = await _lire();
    comptes.remove(email.trim().toLowerCase());
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_cle, jsonEncode(comptes));
  }
}
