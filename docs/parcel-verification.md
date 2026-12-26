# Vérification — ColisDex

Les essais utilisent des comptes et données synthétiques dans des bases temporaires. Aucun colis ou compte de démonstration n’est ajouté à la base de travail. Aucun commit, push ou déploiement n’est réalisé.

## Résultats

- 91 tests backend réussis : utilisateurs, agences, clients, tarification, véhicules et colis. Le domaine colis comprend 36 tests, dont six scénarios concurrents.
- Huit tests frontend réussis : UUID compatible HTTP, données du calcul automatique et validation de la finalisation.
- Contrôles Django et absence de migration manquante vérifiés. Le raffinement ne modifie pas le schéma : les informations de finalisation sont conservées dans l’instantané de tarification et les événements.
- Lint, TypeScript et build de production réussis.
- Parcours Chrome mobile/bureau : réussis, sans erreur JavaScript.

## Commandes

Depuis `backend` :

```sh
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py test app.users app.agencies app.clients app.billing app.transport app.shipments --noinput
```

Depuis `frontend` :

```sh
npm test
npm run lint
npx tsc --noEmit
npm run build
```

Les tests frontend utilisent le runner natif de Node 22+ et son support de TypeScript, sans nouvelle dépendance de test. Les avertissements expérimentaux de suppression des types sous Node 22.14 sont connus ; les huit tests réussissent.

SQLite utilise un fichier temporaire par processus (`DJANGO_TEST_DB_PATH` permet de le choisir). Les six scénarios concurrents couvrent la numérotation, les reprises d’enregistrement, la double collecte, émission face à modification, paiement face à changement de prix et reprise concurrente d’une création payée. Un test de panne de paiement vérifie le rollback du colis, du paiement, du compteur et des rattachements d’images. Le test historique de migration des agences restaure toutes les feuilles du graphe de migrations pour rétablir les tables dépendantes.

## Parcours Chrome courant

Chrome sans écran, piloté par l’installation Playwright disponible sur la machine. Un proxy local transmet les pages du frontend et les appels API à Django sur une base SQLite isolée. Les fichiers multipart réels sont transmis sans interception de leurs octets.

1. Connexion Agent, enregistrement en sept étapes : Expéditeur, Destinataire, Parcours, Colis et tarif, Vérification, Prix et paiement, Étiquette.
2. Création client par défaut, sélection existante via « Client existant », validations propres à chaque client, brouillons conservés sur Précédent/Continuer. L’ancienne action de copie automatique de l’expéditeur reste supprimée.
3. Agences uniquement en listes déroulantes. Choix de remise au clavier avec les flèches, exclusivité des deux modes, exigences de l’adresse à domicile.
4. Un seul champ photo, aperçu et validation d’un vrai PNG. Absence de bouton de retour aux colis, de recherche d’agence, de bouton de calcul et de case « Je confirme ce devis » dans l’enregistrement.
5. Calcul automatique STANDARD après saisie valide : réponse de 10,6 kg artificiellement retardée, saisie suivante de 12,6 kg traitée en premier. Le résultat récent demeure affiché après l’arrivée de l’ancienne réponse et Continuer reste désactivé pendant le calcul courant.
6. Cartes STANDARD/FORFAIT : disparition du poids et effacement des valeurs sans objet au changement de type ; rejet du FORFAIT sous le minimum.
7. STANDARD domicile : calcul de 330 MAD, modification Agent à 250 MAD avec motif, choix PAID et reconnaissance explicite des 250 MAD reçus. Création atomique du colis et du paiement, original/final et audit vérifiés dans la réponse serveur.
8. Simulation d’un échec de préparation d’étiquette : le colis reste sauvegardé et la reprise ne le recrée pas. Émission réussie ensuite, verrou Agent vérifié avant ouverture de la page imprimable, puis rechargement de la page de ticket avec le même colis et le bouton Réimprimer.
9. FORFAIT non payé : devis de 300 MAD puis conflit simulé de devis à 350 MAD. Le choix de prix est effacé et exige une nouvelle confirmation. Après enregistrement à 350 MAD, aucun paiement n’existe.
10. Fiche existante non payée : ouverture explicite de Prix et paiement, modification du FORFAIT de base à 400 MAD, accord final à 380 MAD avec motif, enregistrement réussi par Agent. Les modifications descriptives seules conservent le prix convenu (test backend).
11. Hub enregistrant pour Casablanca vers Rabat : PAID est indisponible et la restriction origine/destination est expliquée. Le backend refuse également une tentative directe ; un hub réellement à l’origine/destination conserve ses droits normaux.
12. Revue à 320, 390, 768, 1024 et 1440 px sans débordement horizontal de la page. Captures dans `/tmp/colisdex-qa-artifacts/finalization-*.png` ; journal du parcours dans `/tmp/colisdex-refined-browser.log`.

Les 401 avant connexion, la requête de calcul abandonnée et les erreurs 400/409/503 intentionnellement provoquées font partie des essais attendus. Aucune erreur JavaScript (`pageerror`) n’est relevée dans les parcours terminés.

## Impression et codes

Le test remplace `window.print` seulement dans son propre contexte de navigateur, puis vérifie qu’il est demandé après le succès serveur. Les tests API vérifient le verrou, les réémissions et l’état du paiement figé à chaque émission. L’étiquette conserve son CSS 100 × 150 mm, son QR et son Code 128 ; aucun générateur n’a été remplacé dans ce raffinement.

La vérification précédente a aussi produit un PDF Chrome du rendu d’impression et décodé indépendamment QR et Code 128 avec Apple Vision : tous deux correspondaient au numéro affiché. Ces contrôles ne prouvent aucun tirage physique. Les réémissions de l’application sont auditées ; le navigateur ne permet pas de compter les impressions natives, copies PDF ou rechargements comme des tirages matériels vérifiés.

## Contrôles bloqués / non exécutés

- Concurrence sur une instance PostgreSQL réelle : non exécutée ; les tests concurrents utilisent SQLite IMMEDIATE. PostgreSQL utilise `select_for_update`.
- Caméra et clavier d’un téléphone physique : non exécutés. L’unique champ de fichiers permet le choix caméra/galerie selon le navigateur mobile ; le fichier a été fourni par l’automatisation.
- Dialogue natif interactif, imprimante et lecteur matériel 100 × 150 mm : non exécutés.
- Lecteur d’écran et audit axe automatisé : non exécutés. Les contrôles exclusifs utilisent des radios natifs stylés, libellés et interactions clavier vérifiés dans Chrome.

Les journaux, captures et bases temporaires ne sont pas nécessaires au fonctionnement de l’application.
