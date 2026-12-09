import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/models/bien_etre.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/utils/dates.dart';
import 'package:mon_cycle/widgets/auth_page.dart';
import 'package:mon_cycle/widgets/entete_retour.dart';
import 'package:mon_cycle/widgets/pastille_choix.dart';

const _activites = ['Marche', 'Course', 'Yoga', 'Vélo', 'Natation', 'Autre'];
const _teal = Color(0xFF3FA796);

/// Profil > Mon bien-être (facultatif, pour aujourd'hui).
class BienEtreScreen extends StatefulWidget {
  const BienEtreScreen({super.key});

  @override
  State<BienEtreScreen> createState() => _BienEtreScreenState();
}

class _BienEtreScreenState extends State<BienEtreScreen> {
  late final DateTime _jour;
  late BienEtre _be;

  @override
  void initState() {
    super.initState();
    _jour = dateSeule(DateTime.now());
    _be = CycleStore.instance.bienEtre(_jour) ?? const BienEtre();
  }

  Future<void> _choisirActivite() async {
    var minutes = _be.minutesActivite == 0 ? 30 : _be.minutesActivite;
    var type = _be.activite ?? 'Marche';
    final resultat = await showDialog<(int, String)?>(
      context: context,
      builder: (c) => StatefulBuilder(
        builder: (c, setLocal) => AlertDialog(
          title: const Text('Activité physique'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  IconButton(
                    onPressed: minutes > 5 ? () => setLocal(() => minutes -= 5) : null,
                    icon: const Icon(Icons.remove_circle_outline),
                  ),
                  Text('$minutes min',
                      style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
                  IconButton(
                    onPressed: minutes < 300 ? () => setLocal(() => minutes += 5) : null,
                    icon: const Icon(Icons.add_circle_outline),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final a in _activites)
                    PastilleChoix(
                      label: a,
                      selectionnee: type == a,
                      onTap: () => setLocal(() => type = a),
                    ),
                ],
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(c, (0, '')),
              child: const Text('Effacer'),
            ),
            TextButton(
              onPressed: () => Navigator.pop(c, (minutes, type)),
              child: const Text('Valider'),
            ),
          ],
        ),
      ),
    );
    if (resultat == null) return;
    setState(() {
      _be = resultat.$1 == 0
          ? _be.copie(minutesActivite: 0, effacerActivite: true)
          : _be.copie(minutesActivite: resultat.$1, activite: resultat.$2);
    });
  }

  Future<void> _enregistrer() async {
    final messenger = ScaffoldMessenger.of(context);
    await CycleStore.instance.enregistrerBienEtre(_jour, _be);
    messenger.showSnackBar(const SnackBar(content: Text('Enregistré.')));
    if (!mounted) return;
    if (context.canPop()) {
      context.pop();
    } else {
      context.go('/profil');
    }
  }

  @override
  Widget build(BuildContext context) {
    final activite = _be.minutesActivite == 0
        ? 'Appuyez pour ajouter'
        : '${_be.minutesActivite} min · ${_be.activite ?? 'Activité'}';

    return AuthPage(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const EnteteRetour('Mon bien-être', retourVers: '/profil'),
          const Padding(
            padding: EdgeInsets.only(left: 4, top: 4, bottom: 10),
            child: Text(
              "Facultatif · aujourd'hui",
              style: TextStyle(fontSize: 13, color: AppColors.muted),
            ),
          ),
          _Bloc(
            titre: 'Sommeil',
            child: Row(
              children: [
                for (var i = 0; i < 5; i++)
                  Padding(
                    padding: const EdgeInsets.only(right: 12),
                    child: GestureDetector(
                      onTap: () => setState(() {
                        // un second appui sur la dernière pastille remet à zéro
                        _be = _be.copie(
                          sommeil: _be.sommeil == i + 1 ? i : i + 1,
                        );
                      }),
                      child: Container(
                        width: 28,
                        height: 28,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: i < _be.sommeil ? AppColors.primary : AppColors.lavande,
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          InkWell(
            borderRadius: BorderRadius.circular(16),
            onTap: _choisirActivite,
            child: _Bloc(
              titre: 'Activité physique',
              child: Text(
                activite,
                style: const TextStyle(fontSize: 13, color: AppColors.muted),
              ),
            ),
          ),
          const SizedBox(height: 12),
          _Bloc(
            titre: 'Hydratation',
            child: Row(
              children: [
                for (var i = 0; i < 8; i++)
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: GestureDetector(
                      onTap: () => setState(() {
                        _be = _be.copie(verres: _be.verres == i + 1 ? i : i + 1);
                      }),
                      child: Container(
                        width: 26,
                        height: 34,
                        decoration: BoxDecoration(
                          color: i < _be.verres ? AppColors.violet : AppColors.lavande,
                          borderRadius: BorderRadius.circular(7),
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          _Bloc(
            titre: "Niveau d'énergie",
            child: SliderTheme(
              data: SliderThemeData(
                trackHeight: 10,
                activeTrackColor: _teal,
                inactiveTrackColor: AppColors.lavande,
                thumbColor: _teal,
                overlayShape: SliderComponentShape.noOverlay,
                thumbShape: const RoundSliderThumbShape(enabledThumbRadius: 9),
              ),
              child: Slider(
                value: _be.energie,
                onChanged: (v) => setState(() => _be = _be.copie(energie: v)),
              ),
            ),
          ),
          const SizedBox(height: 20),
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: AppColors.lavande,
              borderRadius: BorderRadius.circular(12),
            ),
            child: const Text(
              'Ces tendances sont des observations personnelles, pas des conclusions médicales.',
              style: TextStyle(fontSize: 12.5, height: 1.4, color: AppColors.titre),
            ),
          ),
          const SizedBox(height: 28),
          FilledButton(onPressed: _enregistrer, child: const Text('Enregistrer')),
        ],
      ),
    );
  }
}

class _Bloc extends StatelessWidget {
  final String titre;
  final Widget child;
  const _Bloc({required this.titre, required this.child});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.line),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            titre,
            style: const TextStyle(
              fontSize: 14.5,
              fontWeight: FontWeight.w800,
              color: AppColors.titre,
            ),
          ),
          const SizedBox(height: 12),
          child,
        ],
      ),
    );
  }
}
