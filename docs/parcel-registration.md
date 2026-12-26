# ColisDex — enregistrement et gestion des colis

Le formulaire comporte sept étapes : **Expéditeur**, **Destinataire**, **Parcours**, **Colis et tarif**, **Vérification**, **Prix et paiement**, puis **Étiquette**. Les deux premières ouvrent la création d’un client, avec un bouton « Client existant » pour rechercher une fiche. Les saisies sont conservées lors des retours entre étapes.

## Installation

Depuis `backend` :

```sh
uv sync
uv run python manage.py migrate
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py test app.users app.agencies app.clients app.billing app.transport app.shipments
```

Depuis `frontend` : `npm ci`, puis `npm test`, `npm run lint`, `npx tsc --noEmit` et `npm run build`.
Aucun déploiement n’est réalisé. Les migrations ont été exercées sur des bases de vérification isolées. Au contrôle local final, aucune migration `shipments` n’est en attente sur la base configurée ; les données de démonstration restent dans les bases temporaires.

Les photos JPEG/PNG/WebP sont vérifiées puis réencodées en JPEG, sans métadonnées EXIF. Elles sont stockées dans la base, transactionnellement, sans URL publique ni MEDIA_URL. Sauvegarder cette base inclut donc les preuves photographiques ; prévoir sa croissance. Une photo retirée d’un colis est archivée et demeure une preuve attachée, accessible aux mêmes rôles autorisés. Le dernier cliché actif ne peut pas être retiré.

Configuration facultative par environnement :

| Variable | Défaut |
| --- | --- |
| `PARCEL_IMAGE_MAX_BYTES` | 8388608 (8 Mio) |
| `PARCEL_IMAGE_MAX_COUNT` | 6 photos actives par colis |
| `PARCEL_IMAGE_MAX_PIXELS` | 25000000 |
| `PARCEL_TEMP_UPLOAD_HOURS` | 24 |
| `PARCEL_TEMP_UPLOAD_MAX_COUNT` | 24 dépôts temporaires par utilisateur |

Exécuter régulièrement `uv run python manage.py cleanup_parcel_uploads`, par exemple chaque heure avec le planificateur de l’exploitation. La commande ne supprime jamais les preuves attachées. Le dépôt nettoie aussi les temporaires expirés de son auteur. Les clients créés dans le formulaire sont immédiatement persistés et restent disponibles si le colis échoue ; le formulaire le précise. Aucun brouillon sensible n’est conservé dans localStorage.

## API

Préfixe `/api/v1`, authentification par cookies et protection CSRF existantes.

| Méthode et chemin | Usage |
| --- | --- |
| `GET /parcels/` | Liste paginée (20), recherche dans les informations historiques ; filtres `search`, `status`, `delivery_mode`, `payment=PAID/UNPAID`, `page` |
| `POST /parcels/` | Enregistrement Agent uniquement, avec `submission_key` UUID stable pour les reprises |
| `GET /parcels/options/` | Agences actives pour les sélecteurs, agence de connexion, règle hub et limites photo |
| `POST /parcels/quote/` | Devis calculé par le service de tarification existant et `quote_token` signé, valable une heure |
| `GET /parcels/{id}/` | Détails, photos privées, prix figé, droits et historique |
| `PATCH /parcels/{id}/` | Mise à jour complète des champs de saisie autorisés avec `version` ; motif obligatoire pour Admin |
| `POST /parcels/images/` | Dépôt multipart, champ `file`, temporaire lié à l’utilisateur |
| `GET /parcels/images/{uuid}/` | Image privée, autorisation à chaque accès, `no-store` |
| `DELETE /parcels/images/{uuid}/` | Retrait d’un dépôt temporaire non attaché, par son auteur |
| `POST /parcels/{id}/collect/` | `version`, `expected_total` exact ; Admin choisit aussi `collecting_agency` active |
| `POST /parcels/{id}/labels/` | `version` ; émission/réémission persistée, renvoie le colis et l’URL d’étiquette |
| `GET /parcels/{id}/labels/{uuid}/` | Page privée 100 × 150 mm, issue d’un instantané d’émission |
| `POST /parcels/{id}/cancel/` | Admin uniquement, `version` et `reason` obligatoire |

Les endpoints existants `/clients/`, `/clients/{id}/`, `/clients/duplicates/` sont réutilisés pour le répertoire global et la création. Les Agents n’obtiennent aucun droit supplémentaire pour modifier un client.

Pour créer un colis (contrat mis à jour) : `sender`, `recipient`, `destination_agency`, `delivery_mode` (`PICKUP` ou `HOME_DELIVERY`), `description`, `image_ids`, `pricing_type`, `actual_weight` (STANDARD) ou `manual_amount` (FORFAIT), `quote_token`, `submission_key`. Un hub fournit `origin_agency` ; une agence ordinaire utilise son agence, verrouillée côté serveur. Une livraison domicile ajoute `delivery_address`, `delivery_city`, `delivery_country` ISO alpha-2 et `delivery_phone` international. Les champs d’agence d’enregistrement, d’acteur, de statut et de montant total ne sont jamais acceptés comme valeurs de saisie.


`price_action` et `payment_choice` sont obligatoires à l’enregistrement :

- `price_action=CONFIRM` conserve le montant du devis courant. Un `final_amount` fourni avec CONFIRM est refusé.
- `price_action=MODIFY` exige `final_amount` et `adjustment_reason` non vide. L’Agent qui enregistre peut négocier le prix, au-dessus du minimum configuré pour STANDARD ou FORFAIT. Cette autorisation remplace l’ancienne règle réservant la dérogation d’enregistrement à Admin. `override_amount` n’est plus un paramètre accepté ; `/parcels/quote/` calcule uniquement le tarif de base.
- `payment_choice=UNPAID` ne crée aucun paiement.
- `payment_choice=PAID` exige `cash_acknowledged=true` et `expected_total` égal au prix final convenu. Le montant reçu est affiché explicitement avant validation. L’Agent doit appartenir à l’origine ou à la destination ; un hub qui enregistre pour une autre origine n’obtient aucun droit d’encaissement supplémentaire.

L’API revalide d’abord le devis et la configuration, puis finalise le prix, crée le colis et, si demandé, son encaissement intégral dans une seule transaction. Toute erreur annule le colis, le paiement et les rattachements de photos de cette tentative. Les dépôts temporaires restent disponibles pour une reprise. `pricing_snapshot.finalization` enregistre `original_amount`, `final_amount`, `adjusted`, `action`, `reason`, `actor`, `actor_name` et `at`. Le détail de calcul et les paramètres appliqués restent dans le même instantané ; l’événement `PRICE_FINALIZED` conserve l’historique des finalisations.

Une modification descriptive/photo conserve le prix convenu, même si la configuration a changé. Toute modification de prix, clients, parcours ou livraison impose de rouvrir **Prix et paiement**, recalculer puis transmettre explicitement `price_action` avec le nouveau devis. PATCH ne peut pas enregistrer de paiement ; l’encaissement ultérieur utilise l’opération dédiée. Les prix payés restent verrouillés pour tous, y compris Admin.

Un devis devenu différent ou expiré renvoie HTTP 409, code `quote_changed`, avec `error.details.quote` et `error.details.quote_token`. Il faut afficher puis confirmer ces valeurs avant une nouvelle soumission. Les versions concurrentes renvoient 409 et imposent de recharger la fiche. Une reprise strictement identique de l’enregistrement renvoie le colis déjà créé ; la réutilisation de la même clé pour une saisie différente est refusée.

## Permissions et cycle de vie

- Un Agent actif enregistre depuis son agence active. Admin gère les colis existants mais ne peut pas en enregistrer.
- Admin voit tout. Un Agent voit les colis liés à son agence par origine, enregistrement, destination ou emplacement actuel. Les hubs n’ont pas de portée globale. Les Drivers n’ont aucun accès.
- Origine, enregistrement, utilisateur d’enregistrement et numéro de suivi restent historiques. Les références clients/agences sont conservées avec leurs instantanés ; une modification du répertoire ne réécrit pas les informations du colis.
- Avant émission, l’agence d’enregistrement et Admin peuvent modifier. La seule visibilité à l’origine ou à destination ne permet pas de modifier.
- Toute émission/reprise fige les informations de l’étiquette à cet instant et verrouille immédiatement les modifications Agent. Les agences autorisées à consulter peuvent émettre/réémettre. Admin modifie avec motif et historique.
- Le prix, ses données d’entrée, les clients, le parcours et la livraison sont verrouillés après paiement pour tous, y compris Admin. Le contenu descriptif et les photos restent modifiables selon les autres droits. Une modification du prix exige une finalisation explicite, un motif si le montant est négocié et un audit ; elle ne peut pas contourner le verrou de paiement.
- Encaissement atomique à la création ou séparé ensuite, intégral et en espèces uniquement : Agent de l’origine/destination ou Admin. Le serveur prend le montant enregistré, compare la confirmation, verrouille le colis et garantit un seul paiement. L’agence d’encaissement Admin est explicitement choisie parmi les agences actives, sans impersonation.
- Seul Admin peut annuler, avec motif. Le paiement est conservé et une annulation payée est signalée pour suivi financier. Aucun remboursement ni correction de paiement automatique.
- Création en `REGISTERED` (Enregistré), seule transition disponible ensuite : `CANCELLED` (Annulé). Les autres états demandés existent dans le modèle, sans action de transition exposée.

Les opérations conséquentes sont atomiques. PostgreSQL utilise des verrous de ligne ; SQLite utilise des transactions IMMEDIATE avec délai d’attente. Le verrou du tarif singleton protège aussi la création du premier compteur d’une ville/date. Les verrous de colis couvrent mise à jour, émission, encaissement et annulation ; la version évite d’appliquer une confirmation devenue obsolète. L’unicité du suivi, de la clé de soumission et du paiement est aussi imposée par la base.

## Calcul automatique et reprise

Les agences utilisent uniquement des listes déroulantes. Les modes de remise et types de tarification utilisent deux choix exclusifs avec navigation clavier native. Un seul champ photo permet de choisir plusieurs images ; le sélecteur du téléphone donne accès aux sources caméra/galerie selon le navigateur.

Le calcul est demandé au serveur après 300 ms de saisie valide. Les requêtes remplacées sont annulées et leurs réponses ignorées ; le bouton Continuer reste bloqué tant que le calcul courant est absent, invalide ou en cours. STANDARD affiche uniquement le poids ; FORFAIT affiche uniquement le montant saisi et contrôle son minimum côté serveur. Le montant calculé et son détail sont en lecture seule : aucun bouton de calcul ni case de confirmation de devis. La décision explicite se fait ensuite dans Prix et paiement.

Après **Enregistrer et continuer**, la page passe à l’étiquette du colis sauvegardé et ajoute `?parcel={id}` à l’URL. Un rechargement relit cette fiche, sans recréer le colis ni le paiement. Un échec d’impression garde le colis et permet de réessayer. L’émission d’étiquette reste une opération distincte ; le verrou Agent est enregistré avant l’ouverture du dialogue, même pour un colis non payé.

## Suivi et impression

`CD{préfixe}-{JJMMAA}{séquence}`, date d’enregistrement en `Africa/Casablanca`, ville de l’origine même pour un hub. Normalisation NFKD, suppression des caractères non ASCII, conversion en majuscules et conservation de A–Z : les deux premières lettres donnent le préfixe. Une lettre est complétée par X ; aucune lettre latine utilisable donne XX (ex. 東京). Tous les noms donnant le même préfixe partagent le compteur quotidien. Le compteur commence à 001, dépasse 999 et n’est jamais réinitialisé/réutilisé pour une date existante.

L’étiquette utilise `qrcode` et `python-barcode` Code 128 ; les deux codes contiennent exactement le numéro de suivi, sans URL. Ni CIN ni photos. Les dimensions et zones des codes sont indépendantes de la longueur du contenu. Les textes exceptionnellement longs sont abrégés sur l’étiquette avec une mention renvoyant à la fiche complète. La valeur du paiement est explicitement celle de l’émission ; la réimpression crée un nouvel instantané et une nouvelle entrée d’historique.

L’émission est persistée avant la navigation de la fenêtre d’impression. L’annulation du dialogue ne retire pas le verrou. Le navigateur ne permet pas de prouver qu’une impression physique a eu lieu. Configurer le pilote sur 100 × 150 mm, échelle 100 %, sans en-tête ni pied de page. Une validation sur l’imprimante et le lecteur utilisés en exploitation reste nécessaire.

## Périmètre

Aucune expédition intermédiaire, tournée, scan de transport, réception, remise finale, commission ou reporting n’est implémenté. Il n’existe pas encore d’affectation de route supplémentaire à prendre en compte dans la visibilité.

## Vérification de cette livraison

- Django : contrôles système et absence de migration manquante vérifiés. La suite métier, les tests de finalisation/encaissement atomique et les scénarios concurrents passent (résultats détaillés dans le rapport). Voir `docs/parcel-verification.md`.
- Frontend : lint, TypeScript et build de production vérifiés.
- Chrome : parcours mobile et bureau sur une base SQLite isolée, enregistrement domicile avec photo, devis, émission, verrou Agent, espèces, modification descriptive Admin après paiement et annulation payée. Escape ferme le panneau ; le fond de l’application est inerte pendant son ouverture.
- Revue responsive aux largeurs 320, 390, 768, 1024 et 1440 px ; aucun débordement horizontal de la page lors de la vérification. Les tableaux peuvent défiler dans leur propre conteneur.
- Impression : PDF produit par le moteur d’impression Chrome avec le CSS 100 × 150 mm. Pour éviter le blocage du dialogue natif dans Chrome sans écran, le test remplace uniquement `window.print` dans son contexte et vérifie sa demande après émission ; le code applicatif n’est pas modifié. Ce test n’atteste ni le dialogue natif interactif ni une impression physique.
- Les deux codes du rendu écran sont décodés par Apple Vision, indépendamment des bibliothèques de génération, et correspondent au suivi affiché.
- Bloqués/non exécutés : concurrence sur un serveur PostgreSQL réel, impression et lecture sur le matériel d’exploitation, capture avec une caméra de téléphone physique, audit automatisé axe et essai avec lecteur d’écran.

Sources des bibliothèques : [qrcode](https://pypi.org/project/qrcode/), [python-barcode SVGWriter](https://python-barcode.readthedocs.io/en/stable/writers.html), [Pillow Image](https://pillow.readthedocs.io/en/stable/reference/Image.html).

Les réémissions déclenchées depuis la fiche sont enregistrées. Un rechargement de document, une copie du PDF ou une commande native du navigateur ne permet pas de compter les tirages physiques ; la page renvoie donc à la fiche pour demander une nouvelle émission applicative.
