import 'package:flutter/material.dart';
import 'package:mon_cycle/data/assistant_store.dart';
import 'package:mon_cycle/theme/app_theme.dart';
import 'package:mon_cycle/widgets/champ_pilule.dart';
import 'package:mon_cycle/widgets/pastille_choix.dart';

class AssistantScreen extends StatefulWidget {
  const AssistantScreen({super.key});

  @override
  State<AssistantScreen> createState() => _AssistantScreenState();
}

class _AssistantScreenState extends State<AssistantScreen> {
  final _question = TextEditingController();
  final _defilement = ScrollController();

  @override
  void initState() {
    super.initState();
    AssistantStore.instance.addListener(_versLeBas);
    _versLeBas();
  }

  @override
  void dispose() {
    AssistantStore.instance.removeListener(_versLeBas);
    _question.dispose();
    _defilement.dispose();
    super.dispose();
  }

  void _versLeBas() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || !_defilement.hasClients) return;
      _defilement.animateTo(
        _defilement.position.maxScrollExtent,
        duration: const Duration(milliseconds: 250),
        curve: Curves.easeOut,
      );
    });
  }

  void _envoyer([String? texte]) {
    final contenu = texte ?? _question.text;
    if (contenu.trim().isEmpty) return;
    AssistantStore.instance.envoyer(contenu);
    if (texte == null) _question.clear();
  }

  void _info(String message) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: ListenableBuilder(
          listenable: AssistantStore.instance,
          builder: (context, _) {
            final store = AssistantStore.instance;
            final nbElements = store.messages.length + (store.enAttente ? 1 : 0);
            return Column(
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Assistant santé',
                        style: TextStyle(
                          fontSize: 24,
                          fontWeight: FontWeight.w800,
                          color: AppColors.titre,
                        ),
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          for (var i = 0; i < AssistantStore.categories.length; i++) ...[
                            if (i > 0) const SizedBox(width: 8),
                            Expanded(
                              child: PastilleChoix(
                                label: AssistantStore.categories[i],
                                etire: true,
                                hauteur: 36,
                                selectionnee:
                                    store.categorie == AssistantStore.categories[i],
                                onTap: () => store
                                    .choisirCategorie(AssistantStore.categories[i]),
                              ),
                            ),
                          ],
                        ],
                      ),
                      const SizedBox(height: 10),
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: AppColors.lavande,
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: const Text(
                          'Assistant automatisé, sur ressources de santé : ni diagnostic ni prescription. Urgence : appelez les secours.',
                          style: TextStyle(
                            fontSize: 12,
                            height: 1.4,
                            color: AppColors.titre,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                Expanded(
                  child: ListView.builder(
                    controller: _defilement,
                    padding: const EdgeInsets.fromLTRB(16, 14, 16, 8),
                    itemCount: nbElements,
                    itemBuilder: (context, i) {
                      if (i >= store.messages.length) {
                        return const _BulleAttente();
                      }
                      return _Bulle(
                        message: store.messages[i],
                        onSignaler: () => _info(
                            'Merci, votre signalement a été pris en compte.'),
                      );
                    },
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          for (final s in AssistantStore.suggestions[store.categorie]!)
                            PastilleChoix(
                              label: s,
                              selectionnee: false,
                              onTap: () => _envoyer(s),
                            ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      InkWell(
                        borderRadius: BorderRadius.circular(16),
                        onTap: () => _info(
                            'Bientôt : trouver un professionnel de santé près de vous.'),
                        child: Container(
                          padding: const EdgeInsets.symmetric(vertical: 14),
                          decoration: BoxDecoration(
                            color: AppColors.primarySoft,
                            borderRadius: BorderRadius.circular(16),
                          ),
                          child: const Center(
                            child: Text(
                              "Besoin d'un avis ? Consulter un gynécologue ›",
                              style: TextStyle(
                                fontSize: 13.5,
                                fontWeight: FontWeight.w700,
                                color: AppColors.primary,
                              ),
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: ChampPilule(
                              controller: _question,
                              hint: 'Écrivez votre question...',
                              action: TextInputAction.send,
                              onSubmitted: (_) => _envoyer(),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Material(
                            color: AppColors.primary,
                            shape: const CircleBorder(),
                            child: InkWell(
                              customBorder: const CircleBorder(),
                              onTap: _envoyer,
                              child: const SizedBox(
                                width: 52,
                                height: 52,
                                child: Icon(Icons.arrow_forward, color: Colors.white),
                              ),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _Bulle extends StatelessWidget {
  final MessageChat message;
  final VoidCallback onSignaler;
  const _Bulle({required this.message, required this.onSignaler});

  @override
  Widget build(BuildContext context) {
    final moi = message.deMoi;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: LayoutBuilder(
        builder: (context, box) => Align(
          alignment: moi ? Alignment.centerRight : Alignment.centerLeft,
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: box.maxWidth * 0.86),
            child: Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: moi ? AppColors.primary : Colors.white,
                borderRadius: BorderRadius.circular(18),
                border: moi ? null : Border.all(color: AppColors.line),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    message.texte,
                    style: TextStyle(
                      fontSize: 14.5,
                      height: 1.4,
                      fontWeight: moi ? FontWeight.w600 : FontWeight.w400,
                      color: moi ? Colors.white : AppColors.text,
                    ),
                  ),
                  if (message.signalable) ...[
                    const SizedBox(height: 14),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        InkWell(
                          onTap: onSignaler,
                          child: const Text(
                            'Signaler cette réponse',
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w700,
                              color: AppColors.primary,
                            ),
                          ),
                        ),
                        if (message.source != null)
                          Text(
                            'Source : ${message.source}',
                            style: const TextStyle(
                              fontSize: 12,
                              color: AppColors.muted,
                            ),
                          ),
                      ],
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _BulleAttente extends StatelessWidget {
  const _BulleAttente();

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.only(bottom: 12),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: AppColors.line),
        ),
        child: const Text(
          'Réponse en cours…',
          style: TextStyle(
            fontSize: 13.5,
            fontStyle: FontStyle.italic,
            color: AppColors.muted,
          ),
        ),
      ),
    );
  }
}
