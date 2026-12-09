import 'package:flutter/material.dart';

class AppColors {
  static const primary = Color(0xFFE8567A);
  static const primaryDark = Color(0xFFC9456A);
  static const primarySoft = Color(0xFFFDE8EE);
  static const background = Color(0xFFFFF8FA);
  static const titre = Color(0xFF5B2A4A);
  static const text = Color(0xFF2B1B24);
  static const muted = Color(0xFF8A7A82);
  static const line = Color(0xFFF1E6EA);
  static const lavande = Color(0xFFECE8F7);
  static const violet = Color(0xFF8E7CC3);
  static const jaune = Color(0xFFF2B134);
  static const erreur = Color(0xFFD93B5C);
  static const erreurFond = Color(0xFFFDECEC);
  static const danger = Color(0xFFC62828);
  static const ok = Color(0xFF2E7D32);
}

class AppTheme {
  static OutlineInputBorder _bordure(Color couleur, [double largeur = 1]) =>
      OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: BorderSide(color: couleur, width: largeur),
      );

  static ThemeData get light {
    return ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(
        seedColor: AppColors.primary,
        primary: AppColors.primary,
        surface: AppColors.background,
      ),
      scaffoldBackgroundColor: AppColors.background,
      textTheme: ThemeData.light().textTheme.apply(
            bodyColor: AppColors.text,
            displayColor: AppColors.text,
          ),
      appBarTheme: const AppBarTheme(
        backgroundColor: AppColors.background,
        foregroundColor: AppColors.titre,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: TextStyle(
          fontSize: 19,
          fontWeight: FontWeight.w700,
          color: AppColors.titre,
        ),
      ),
      cardTheme: CardThemeData(
        color: Colors.white,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(14),
          side: const BorderSide(color: AppColors.line),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: AppColors.primary,
          foregroundColor: Colors.white,
          minimumSize: const Size(0, 52),
          padding: const EdgeInsets.symmetric(horizontal: 24),
          textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
          shape: const StadiumBorder(),
        ),
      ),
      checkboxTheme: CheckboxThemeData(
        fillColor: WidgetStateProperty.resolveWith(
          (etat) => etat.contains(WidgetState.selected)
              ? AppColors.primary
              : Colors.white,
        ),
        checkColor: const WidgetStatePropertyAll(Colors.white),
        side: const BorderSide(color: AppColors.primary, width: 1.5),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
      ),
      switchTheme: SwitchThemeData(
        thumbColor: const WidgetStatePropertyAll(Colors.white),
        trackColor: WidgetStateProperty.resolveWith(
          (etat) => etat.contains(WidgetState.selected)
              ? AppColors.primary
              : const Color(0xFFEBDDE2),
        ),
        trackOutlineColor: const WidgetStatePropertyAll(Colors.transparent),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 15),
        hintStyle: const TextStyle(color: Color(0xFFA89AA1), fontSize: 14),
        errorStyle: const TextStyle(color: AppColors.danger, fontSize: 12),
        border: _bordure(AppColors.line),
        enabledBorder: _bordure(AppColors.line),
        focusedBorder: _bordure(AppColors.primary, 2),
        errorBorder: _bordure(AppColors.danger),
        focusedErrorBorder: _bordure(AppColors.danger, 2),
      ),
    );
  }
}
