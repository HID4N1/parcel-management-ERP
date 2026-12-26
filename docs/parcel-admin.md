# Administration Django des colis

L’administration Django sert à consulter les colis et leurs preuves. Elle réutilise `ParcelPermission` et `visible_parcels`, en plus des permissions Django de consultation et de l’accès staff. Un rôle Admin métier ne donne pas automatiquement accès au site Django ; une permission Django ne contourne pas la portée métier des agences.

La liste présente les noms historiques des clients, jamais leurs numéros d’identité. La recherche porte sur le suivi, les noms et téléphones historiques et actuels. Les filtres couvrent statut, paiement, tarification, remise, agences et création. La pagination affiche 25 colis, du plus récent au plus ancien, avec chargement des références liées.

La fiche regroupe identification, clients, parcours/localisation, contenu, tarification, paiement, impression et audit. Les paiements, émissions/réémissions d’étiquettes, événements et photos actives/archivées sont consultables en lignes liées. Les photos passent par une vue privée du site admin, authentifiée par la session Django, qui vérifie à nouveau le droit de consulter le colis à chaque requête. Les réponses portent `Cache-Control: no-store, private` et `X-Content-Type-Options: nosniff`. Les données binaires ne sont pas chargées pour afficher les lignes de photos.

Aucune écriture métier n’est proposée dans Django admin : création, modification, suppression individuelle et actions de masse sont désactivées, y compris pour les superutilisateurs. Les enregistrements opérationnels et le compteur de suivi n’ont pas de page d’administration indépendante. Cette configuration ne change aucun modèle ni schéma.

Les liens de la fiche ouvrent les parcours existants de l’application, configurés par `FRONTEND_BASE_URL`. L’enregistrement reste réservé au parcours Agent. Les modifications validées, la finalisation du prix, l’encaissement et l’émission d’étiquettes restent dans l’application. L’annulation y reste réservée à Admin, avec motif obligatoire, conservation du paiement et de l’historique, et suivi financier si le colis est payé. Les verrouillages après paiement et après émission restent ceux de ce parcours ; aucun contournement Django admin n’est ajouté.

Vérification ciblée :

```sh
cd backend
.venv/bin/python manage.py check
.venv/bin/python manage.py test app.shipments app.clients.test_admin app.users.test_admin --noinput
.venv/bin/python manage.py makemigrations --check --dry-run
```
