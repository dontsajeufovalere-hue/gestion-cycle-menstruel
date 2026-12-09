import 'dart:math' as math;
import 'package:flutter/material.dart';

/// Cercle en pointillés (jours estimés).
class CerclePointille extends StatelessWidget {
  final double taille;
  final Color couleur;
  final Widget? enfant;
  const CerclePointille({
    super.key,
    required this.taille,
    required this.couleur,
    this.enfant,
  });

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: taille,
      height: taille,
      child: CustomPaint(
        painter: _Pointilles(couleur),
        child: enfant == null ? null : Center(child: enfant),
      ),
    );
  }
}

class _Pointilles extends CustomPainter {
  final Color couleur;
  _Pointilles(this.couleur);

  @override
  void paint(Canvas canvas, Size size) {
    final pinceau = Paint()
      ..color = couleur
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2
      ..strokeCap = StrokeCap.round;
    final rayon = size.width / 2 - 1.5;
    final zone = Rect.fromCircle(center: size.center(Offset.zero), radius: rayon);
    const nombre = 16;
    const pas = 2 * math.pi / nombre;
    for (var i = 0; i < nombre; i++) {
      canvas.drawArc(zone, i * pas, pas * 0.3, false, pinceau);
    }
  }

  @override
  bool shouldRepaint(covariant _Pointilles ancien) => ancien.couleur != couleur;
}
