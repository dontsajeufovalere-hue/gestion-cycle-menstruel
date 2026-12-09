import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mon_cycle/data/cycle_store.dart';
import 'package:mon_cycle/models/regles.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/utils/dates.dart';
import 'package:mon_cycle/widgets/auth_page.dart';
import 'package:mon_cycle/widgets/boite_erreur.dart';
import 'package:mon_cycle/widgets/champ_date.dart';
import 'package:mon_cycle/widgets/entete_retour.dart';
import 'package:mon_cycle/widgets/pastille_choix.dart';

class ReglesScreen extends StatefulWidget {
  const ReglesScreen({super.key});

  @override
  State<ReglesScreen> createState() => _ReglesScreenState();
}

class _ReglesScreenState extends State<ReglesScreen> {
  DateTime _debut = dateSeule(DateTime.now());
  DateTime _fin = dateSeule(DateTime.now());
  bool _enCours = false;
  String _flux = 'Moyen';
  final _commentaire = TextEditingController();

  @override
  void dispose() {
    _commentaire.dispose();
    super.dispose();
  }

  Future<void> _choisir({required bool debut}) async {
    final auj = dateSeule(DateTime.now());
    final choix = await showDatePicker(
      context: context,
      initialDate: debut ? _debut : _fin,
      firstDate: DateTime(auj.year - 2),
      lastDate: auj,
      helpText: debut ? 'Date de début' : 'Date de fin',
    );
    if (choix == null) return;
    setState(() {
      if (debut) {
        _debut = dateSeule(choix);
      } else {
        _fin = dateSeule(choix);
      }
    });
  }

  /// Renvoie (titre, message) s'il y a un problème, sinon null.
  (String, String)? _probleme() {
    final auj = dateSeule(DateTime.now());
    if (!_enCours && _fin.isBefore(_debut)) {
      return (
        'Date de fin antérieure au début.',
        "Corrigez les dates avant d'enregistrer.",
      );
    }
    final nouvelleFin = _enCours ? auj : _fin;
    for (final r in CycleStore.instance.regles) {
      final finExistante = r.fin ?? auj;
      final separees = nouvelleFin.isBefore(r.debut) || _debut.isAfter(finExistante);
      if (!separees) {
        return (
          'Ces dates chevauchent des règles déjà enregistrées.',
          'Choisissez une autre période ou vérifiez vos dates.',
        );
      }
    }
    return null;
  }

  Future<void> _enregistrer() async {
    if (_probleme() != null) return;
    final messenger = ScaffoldMessenger.of(context);
    await CycleStore.instance.ajouterRegles(
      Regles(
        debut: _debut,
        fin: _enCours ? null : _fin,
        flux: _flux,
        commentaire: _commentaire.text.trim(),
      ),
    );
    messenger.showSnackBar(const SnackBar(content: Text('Règles enregistrées.')));
    if (!mounted) return;
    if (context.canPop()) {
      context.pop();
    } else {
      context.go('/');
    }
  }

  @override
  Widget build(BuildContext context) {
    final probleme = _probleme();
    return AuthPage(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const EnteteRetour('Enregistrer mes règles'),
          const SizedBox(height: 12),
          ChampDate(
            label: 'Date de début',
            date: _debut,
            onTap: () => _choisir(debut: true),
          ),
          const SizedBox(height: 18),
          Row(
            children: [
              const Expanded(
                child: Text('Règles toujours en cours',
                    style: TextStyle(fontSize: 15)),
              ),
              Switch(
                value: _enCours,
                onChanged: (v) => setState(() => _enCours = v),
              ),
            ],
          ),
          if (!_enCours) ...[
            const SizedBox(height: 4),
            ChampDate(
              label: 'Date de fin',
              date: _fin,
              onTap: () => _choisir(debut: false),
            ),
          ],
          const SizedBox(height: 22),
          const Text(
            'Flux',
            style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final f in const ['Léger', 'Moyen', 'Abondant'])
                PastilleChoix(
                  label: f,
                  selectionnee: _flux == f,
                  onTap: () => setState(() => _flux = f),
                ),
            ],
          ),
          if (probleme != null) ...[
            const SizedBox(height: 18),
            BoiteErreur(titre: probleme.$1, message: probleme.$2),
          ],
          const SizedBox(height: 18),
          const Text(
            'Commentaire (facultatif)',
            style: TextStyle(fontSize: 12, color: AppColors.muted),
          ),
          const SizedBox(height: 6),
          TextField(controller: _commentaire, minLines: 4, maxLines: 6),
          const SizedBox(height: 28),
          FilledButton(
            onPressed: probleme == null ? _enregistrer : null,
            child: const Text('Enregistrer'),
          ),
        ],
      ),
    );
  }
}
