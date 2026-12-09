/// Suivi facultatif du bien-être d'une journée.
class BienEtre {
  final int sommeil; // 0 à 5
  final int minutesActivite;
  final String? activite;
  final int verres; // 0 à 8
  final double energie; // 0 à 1

  const BienEtre({
    this.sommeil = 0,
    this.minutesActivite = 0,
    this.activite,
    this.verres = 0,
    this.energie = 0,
  });

  BienEtre copie({
    int? sommeil,
    int? minutesActivite,
    String? activite,
    bool effacerActivite = false,
    int? verres,
    double? energie,
  }) =>
      BienEtre(
        sommeil: sommeil ?? this.sommeil,
        minutesActivite: minutesActivite ?? this.minutesActivite,
        activite: effacerActivite ? null : (activite ?? this.activite),
        verres: verres ?? this.verres,
        energie: energie ?? this.energie,
      );

  bool get estVide =>
      sommeil == 0 && minutesActivite == 0 && verres == 0 && energie == 0;

  Map<String, dynamic> toJson() => {
        'sommeil': sommeil,
        'minutesActivite': minutesActivite,
        'activite': activite,
        'verres': verres,
        'energie': energie,
      };

  factory BienEtre.fromJson(Map<String, dynamic> j) => BienEtre(
        sommeil: (j['sommeil'] as num?)?.toInt() ?? 0,
        minutesActivite: (j['minutesActivite'] as num?)?.toInt() ?? 0,
        activite: j['activite'] as String?,
        verres: (j['verres'] as num?)?.toInt() ?? 0,
        energie: (j['energie'] as num?)?.toDouble() ?? 0,
      );
}
