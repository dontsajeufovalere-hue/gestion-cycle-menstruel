import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/theme/app_theme.dart';

class _NavItem {
  final String chemin;
  final String label;
  final IconData icone;
  final IconData iconeActive;
  const _NavItem(this.chemin, this.label, this.icone, this.iconeActive);
}

class AppShell extends StatelessWidget {
  final Widget child;
  const AppShell({super.key, required this.child});

  static const _items = [
    _NavItem('/', 'Accueil', Icons.home_outlined, Icons.home),
    _NavItem('/calendrier', 'Calendrier', Icons.calendar_month_outlined,
        Icons.calendar_month),
    _NavItem('/assistant', 'Assistant', Icons.chat_bubble_outline,
        Icons.chat_bubble),
    _NavItem('/savoir', 'Savoir', Icons.menu_book_outlined, Icons.menu_book),
    _NavItem('/profil', 'Profil', Icons.person_outline, Icons.person),
  ];

  int _indexActif(String chemin) {
    if (chemin.startsWith('/calendrier')) return 1;
    if (chemin.startsWith('/assistant')) return 2;
    if (chemin.startsWith('/savoir')) return 3;
    if (chemin.startsWith('/profil')) return 4;
    return 0; // accueil, et les écrans qui en partent (règles, symptômes)
  }

  @override
  Widget build(BuildContext context) {
    final chemin = GoRouterState.of(context).uri.path;
    final actif = _indexActif(chemin);

    return Scaffold(
      backgroundColor: const Color(0xFFF3E9EE),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 560),
          child: Material(
            color: AppColors.background,
            child: Column(
              children: [
                Expanded(child: child),
                Container(
                  decoration: const BoxDecoration(
                    color: Colors.white,
                    border: Border(top: BorderSide(color: AppColors.line)),
                  ),
                  child: SafeArea(
                    top: false,
                    child: SizedBox(
                      height: 66,
                      child: Row(
                        children: [
                          for (var i = 0; i < _items.length; i++)
                            Expanded(
                              child: _NavBouton(
                                item: _items[i],
                                actif: i == actif,
                                onTap: () => context.go(_items[i].chemin),
                              ),
                            ),
                        ],
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _NavBouton extends StatelessWidget {
  final _NavItem item;
  final bool actif;
  final VoidCallback onTap;
  const _NavBouton(
      {required this.item, required this.actif, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            width: 40,
            height: 28,
            decoration: BoxDecoration(
              color: actif ? AppColors.primarySoft : AppColors.lavande,
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(
              actif ? item.iconeActive : item.icone,
              size: 18,
              color: actif ? AppColors.primary : AppColors.violet,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            item.label,
            style: TextStyle(
              fontSize: 11,
              color: actif ? AppColors.primary : AppColors.muted,
              fontWeight: actif ? FontWeight.w700 : FontWeight.w400,
            ),
          ),
        ],
      ),
    );
  }
}
