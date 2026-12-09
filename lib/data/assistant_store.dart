import 'package:flutter/foundation.dart';

class MessageChat {
  final bool deMoi;
  final String texte;
  final String? source;
  final bool signalable;
  const MessageChat({
    required this.deMoi,
    required this.texte,
    this.source,
    this.signalable = false,
  });
}

/// SIMULATION de l'assistant, tant que l'API n'est pas branchée.
/// Les réponses ci-dessous sont des textes de démonstration : avec l'API,
/// elles viendront du serveur (module « assistant »).
class AssistantStore extends ChangeNotifier {
  AssistantStore._() {
    messages.add(_accueil);
  }
  static final AssistantStore instance = AssistantStore._();

  static const categories = ['Cycle', 'SOPK', 'Génétique', 'Général'];

  static const suggestions = {
    'Cycle': [
      "C'est quoi l'ovulation ?",
      'Règles douloureuses ?',
      'Cycle irrégulier : que faire ?',
    ],
    'SOPK': [
      "C'est quoi le SOPK ?",
      'SOPK et cycle irrégulier ?',
      'Quand consulter ?',
    ],
    'Génétique': [
      "Y a-t-il une part héréditaire ?",
      'Quels examens existent ?',
    ],
    'Général': [
      'Comment mieux dormir ?',
      'Alimentation et cycle ?',
      'Activité physique et règles ?',
    ],
  };

  static const _accueil = MessageChat(
    deMoi: false,
    texte:
        'Bonjour ! Posez-moi vos questions sur le cycle, la santé reproductive ou le bien-être.',
  );

  final List<MessageChat> messages = [];
  String categorie = 'Cycle';
  bool enAttente = false;

  void reinitialiser() {
    categorie = 'Cycle';
    enAttente = false;
    messages
      ..clear()
      ..add(_accueil);
    notifyListeners();
  }

  void choisirCategorie(String c) {
    categorie = c;
    notifyListeners();
  }

  Future<void> envoyer(String question) async {
    final q = question.trim();
    if (q.isEmpty || enAttente) return;
    messages.add(MessageChat(deMoi: true, texte: q));
    enAttente = true;
    notifyListeners();

    await Future.delayed(const Duration(milliseconds: 700));

    final (texte, source) = _reponse(q);
    messages.add(MessageChat(
      deMoi: false,
      texte: texte,
      source: source,
      signalable: true,
    ));
    enAttente = false;
    notifyListeners();
  }

  String _norm(String s) {
    const de = 'àâäéèêëîïôöùûüç';
    const vers = 'aaaeeeeiioouuuc';
    var r = s.toLowerCase();
    for (var i = 0; i < de.length; i++) {
      r = r.replaceAll(de[i], vers[i]);
    }
    return r;
  }

  (String, String?) _reponse(String question) {
    final q = _norm(question);
    if (q.contains('sopk')) {
      return (
        "Le syndrome des ovaires polykystiques (SOPK) est un trouble hormonal fréquent. Il peut se manifester par des cycles irréguliers, de l'acné ou une pilosité plus marquée. Seul un professionnel de santé peut poser le diagnostic : en cas de doute, parlez-en à un médecin.",
        null,
      );
    }
    if (q.contains('ovulation')) {
      return (
        "L'ovulation est la libération d'un ovule par l'ovaire, en général une fois par cycle, environ 14 jours avant les règles suivantes. Elle ne se produit pas à date fixe : le calendrier ne donne qu'une estimation.",
        null,
      );
    }
    if (q.contains('douleur')) {
      return (
        "Des crampes légères à modérées pendant les règles sont fréquentes. Si les douleurs sont intenses, vous empêchent de mener vos activités ou changent par rapport à d'habitude, parlez-en à un professionnel de santé.",
        null,
      );
    }
    if (q.contains('irregulier')) {
      return (
        "Un cycle peut varier de quelques jours d'un mois à l'autre. Des cycles très irréguliers, très longs, ou des règles qui disparaissent plusieurs mois méritent un avis médical. Noter vos dates dans l'application aide le professionnel à vous répondre.",
        null,
      );
    }
    if (q.contains('varie')) {
      return (
        "Il est normal qu'un cycle varie de quelques jours : stress, sommeil, alimentation ou activité physique peuvent jouer. Si les variations sont importantes ou nouvelles, consultez un professionnel de santé.",
        'OMS',
      );
    }
    if (q.contains('consulter')) {
      return (
        "Il est conseillé de consulter en cas de douleurs intenses, de règles très abondantes, de cycles qui changent brusquement ou de règles absentes plusieurs mois. En cas d'urgence, appelez les secours.",
        null,
      );
    }
    return (
      "Je suis en mode démonstration : je ne peux pas encore répondre à cette question. Pour un avis personnalisé, consultez un professionnel de santé.",
      null,
    );
  }
}
