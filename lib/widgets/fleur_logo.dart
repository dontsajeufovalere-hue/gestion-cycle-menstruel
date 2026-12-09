import 'dart:math' as math;
import 'package:flutter/material.dart';

class FleurLogo extends StatelessWidget {
  final double taille;
  const FleurLogo({super.key, this.taille = 165});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: taille,
      height: taille,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(taille * 0.22),
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFFFFC2CC), Colors.white],
        ),
      ),
      child: CustomPaint(painter: _FleurPainter()),
    );
  }
}

class _FleurPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final centre = size.center(Offset.zero);
    final r = size.width;

    final petale = Paint()..color = const Color(0xFFFFA3AE);
    final reflet = Paint()..color = const Color(0xFFFFC9D0);

    for (var i = 0; i < 5; i++) {
      canvas.save();
      canvas.translate(centre.dx, centre.dy);
      canvas.rotate(i * 2 * math.pi / 5);
      canvas.drawOval(
        Rect.fromCenter(
            center: Offset(0, -r * 0.20), width: r * 0.30, height: r * 0.38),
        petale,
      );
      canvas.drawOval(
        Rect.fromCenter(
            center: Offset(0, -r * 0.22), width: r * 0.15, height: r * 0.22),
        reflet,
      );
      canvas.restore();
    }

    canvas.drawCircle(centre, r * 0.11, Paint()..color = const Color(0xFFF6D77A));
    canvas.drawCircle(centre.translate(-r * 0.015, -r * 0.015), r * 0.08,
        Paint()..color = const Color(0xFFFBE9A0));
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
