String? validerEmail(String? valeur) {
  final texte = (valeur ?? '').trim();
  if (texte.isEmpty) return 'Saisissez votre adresse e-mail.';
  if (!RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(texte)) {
    return 'Adresse e-mail invalide.';
  }
  return null;
}

String? validerMotDePasseConnexion(String? valeur) {
  if (valeur == null || valeur.isEmpty) return 'Saisissez votre mot de passe.';
  return null;
}

String? validerNouveauMotDePasse(String? valeur) {
  if (valeur == null || valeur.length < 8) {
    return 'Le mot de passe doit contenir au moins 8 caractères.';
  }
  return null;
}
