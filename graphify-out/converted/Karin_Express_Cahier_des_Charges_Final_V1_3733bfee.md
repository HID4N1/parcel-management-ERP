<!-- converted from Karin_Express_Cahier_des_Charges_Final_V1.docx -->

| SMARTDEX × KARIN EXPRESS \| CAHIER DES CHARGES DÉFINITIF KARIN EXPRESS — PLATEFORME LOGISTIQUE V1.0 Système de Gestion des Expéditions Hub & Spoke (21 Agences : Maroc, France, Suisse), Traçabilité QR Thermique Multi-Colis, Partenaires & Contrôle de Chaîne de Garde |
| --- |

| SYNTHÈSE EXÉCUTIVE — PÉRIMÈTRE VERROUILLÉ VERSION 1.0 Ce Cahier des Charges arrête définitivement l'ensemble des règles métier, tarifaires, logistiques et techniques de la plateforme Karin Express V1.0. Le système pilote 21 agences réparties sur 3 pays (14 au Maroc dont le Hub Central & Pilote de Casablanca, 6 en France et 1 en Suisse), assure la traçabilité QR sur 3 segments (Agence Régionale C → Hub Casablanca A → Voyage International → Agence Destination B), applique une parité fixe (10 MAD = 1 EUR = 1 CHF), verrouille toute remise tant que le paiement intégral en espèces n'est pas encaissé, et gère les commissions partenaires bilatérales à 10 MAD/kg (ou 1,20 €/kg). |
| --- |

| Paramètre Contractuel | Spécification Verrouillée |
| --- | --- |
| Client | Karin Express (Transport International de Colis — Maroc, France, Suisse) |
| Prestataire Technique | SmartDex (smartdex.ma — Ingénierie Logicielle & Systèmes ERP) |
| Réseau Déployé | 21 Agences : 14 Maroc (Hub & Pilote : Casablanca) • 6 France • 1 Suisse (Genève) |
| Cadence & Flotte V1.0 | 2 voyages internationaux / mois • Durée de transit : 4 à 5 jours • Flotte initiale : 2 camions/vans |
| Tarification & Parité | 20 MAD/kg (Min 200 MAD < 10 kg) ou Forfait • Tout Compris • 100 % Cash • Parité fixe : 10 MAD = 1 EUR = 1 CHF |
| Commissions Partenaires | Bilatérale au poids : 10 MAD/kg (ou 1,20 EUR/kg) — Partenaire Apporteur & Partenaire Distributeur |
| Calendrier & Démarrage | 8 Semaines (Sem. 1–3 Dev, Sem. 4–6 Pilote Casablanca, Sem. 7 Sécurité, Sem. 8 Généralisation) • Démarrage vierge Jour 1 |


01  RÉSEAU DES 21 AGENCES & CINÉMATIQUE HUB & SPOKE (3 SEGMENTS)
L'activité de Karin Express repose sur une architecture en étoile (Hub & Spoke) sur 3 pays : les 13 agences régionales marocaines acheminent leurs colis vers le Hub Central de Casablanca via un transport national dédié, avant l'embarquement sur les voyages internationaux (2 départs par mois, 4 à 5 jours de transit, 2 camions/vans) à destination de la France et de la Suisse.
| Figure 1 — Cinématique complète en 3 segments : Agence Régionale C → Hub Casablanca (Pilote) → Transit International → Réconciliation & Remise Agence B. |
| --- |

1.1 Cartographie Officielle des 21 Agences (Maroc, France & Suisse)
| Zone Géographique | Villes & Agences Intégrées (Total : 21) | Rôle Opérationnel dans le Système |
| --- | --- | --- |
| Maroc — Hub Central & Pilote (1) | Casablanca (Agence A — Hub Principal & Site Pilote Semaines 4–6) | Consolidation nationale, dépôts directs, départ/arrivée international |
| Maroc — Agences Régionales (13) | Tanger, Safi, Rabat, El Jadida, Meknès, Agadir, Kénitra, Oujda, Fès, Nador, Béni Mellal, Marrakech, Tétouan | Dépôt comptoir (Segment 1) & navette nationale vers Hub Casablanca |
| France — Agences Arrivée/Départ (6) | Valence, Lyon, Grenoble, Chambéry, Annemasse, Annecy | Réconciliation déchargement, encaissement solde & remise client |
| Suisse — Agence Arrivée/Départ (1) | Genève | Réconciliation déchargement, encaissement CHF (1 CHF = 10 MAD) & remise |

02  RÈGLES FINANCIÈRES, COMMISSIONS PARTENAIRES & GESTION DES ÉCARTS
| Figure 2 — Décomposition d'une expédition multi-pièces, parité fixe (10 MAD = 1 € = 1 CHF), commission partenaire (10 MAD/kg) et étiquette thermique 100×150 mm. |
| --- |

| Règle Métier Verrouillée | Comportement Exact du Système V1.0 |
| --- | --- |
| Parité Monétaire Permanente | 10 MAD = 1 EUR = 1 CHF (taux fixe verrouillé dans le système pour tous les calculs, conversions et reçus). |
| Grille Tarifaire Standard | 20 MAD / kg (soit 2 EUR / kg ou 2 CHF / kg). Tout colis de poids inférieur à 10 kg est facturé au forfait minimum de 200 MAD (20 EUR / 20 CHF). |
| Mode Forfait (Colis Volumineux) | Pour les colis encombrants ou hors gabarit, l'Agent saisit manuellement un prix Forfait (tracé dans le journal d'audit). |
| Règle Tout Compris & Cash | Tous les paiements sont effectués en espèces (Cash) uniquement en agence. Le tarif est 100 % tout compris (droits de douane inclus, aucun frais supplémentaire caché). |
| Verrou Absolu de Paiement (Gate 100 %) | Aucune expédition ne peut quitter l'agence finale (Agence B) sans être payée à 100 %. Le règlement intégral s'effectue soit à l'agence de départ (Payé Départ), soit à l'agence d'arrivée avant remise (Payé Arrivée). |
| Partenaire Apporteur (Inbound) | Lorsqu'un partenaire confie des colis à Karin pour acheminement vers FR/CH, le système applique automatiquement une commission facturée de 10 MAD / kg (ou 1,20 EUR / kg). |
| Partenaire Distributeur (Outbound) | Lorsque Karin confie la distribution finale d'un colis à un partenaire local, le système enregistre une commission due au partenaire de 10 MAD / kg (ou 1,20 EUR / kg). |
| Affectation Auto des Manquants | Lors du contrôle au déchargement, tout colis déclaré MANQUANT est signalé à l'Administrateur et automatiquement réaffecté au manifeste du prochain voyage. |

03  ACTEURS DU SYSTÈME & MATRICE DES PERMISSIONS (RBAC)
| Fonctionnalité Système | Administrateur | Agent / Hub Casa | Chauffeur |
| --- | --- | --- | --- |
| Configurer les 21 Agences, Utilisateurs & Véhicules (2 camions+) | Accès Complet | Lecture | Refusé |
| Enregistrer Expédition (20 MAD/kg, Min 200, Forfait, Partenaire) | Accès Complet | Agence Attitrée | Refusé |
| Imprimer Étiquettes QR 100×150 mm (Popup Navigateur Standard) | Accès Complet | Agence Attitrée | Refusé |
| Modifier / Annuler une Expédition après Impression QR | Validation & Exécution | Demande à Admin | Refusé |
| Scanner Navette Nationale (Agence C → Hub Casablanca) | Accès Complet | Hub Casa (Arrivée) | Chauffeur Navette |
| Scanner Voyage International (2x/mois — Chargement Casa) | Accès Complet | Refusé | Chauffeur Inter. |
| Réconcilier Déchargement Agence B & Reporter les Manquants | Accès Complet | Agence Attitrée | Refusé |
| Encaisser le Paiement Arrivée (Cash) & Libérer le Colis | Accès Complet | Si Payé = 100 % | Refusé |
| Consulter le Suivi Colis sur le Site Web Public Karin | Public (Sans Compte) | Public (Sans Compte) | Public (Sans Compte) |

04  ARCHITECTURE TECHNIQUE & SCHÉMA BASE DE DONNÉES
| Figure 3 — Architecture technique centralisée (Django/DRF + Next.js + PostgreSQL 16) connectant les 21 agences et le site web public. |
| --- |

| -- 1. RÉSEAU 21 AGENCES (MA / FR / CH), UTILISATEURS & FLOTTE CREATE TABLE agencies ( id SERIAL PRIMARY KEY, code VARCHAR(15) UNIQUE NOT NULL, -- ex: 'CASA', 'TNG', 'FES', 'LYON', 'GENEVE' name VARCHAR(100) NOT NULL, country VARCHAR(2) NOT NULL CHECK (country IN ('MA', 'FR', 'CH')), city VARCHAR(100) NOT NULL, is_hub BOOLEAN DEFAULT FALSE, -- TRUE pour Casablanca (Hub & Pilote) address TEXT, latitude DECIMAL(9, 6) NULL, longitude DECIMAL(9, 6) NULL, phone VARCHAR(30), is_active BOOLEAN DEFAULT TRUE ); CREATE TABLE users ( id SERIAL PRIMARY KEY, agency_id INTEGER REFERENCES agencies(id) NULL, role VARCHAR(20) NOT NULL CHECK (role IN ('ADMIN', 'AGENT', 'CHAUFFEUR')), full_name VARCHAR(120) NOT NULL, phone VARCHAR(30) UNIQUE NOT NULL, password_hash TEXT NOT NULL, is_active BOOLEAN DEFAULT TRUE ); CREATE TABLE vehicles ( id SERIAL PRIMARY KEY, plate_number VARCHAR(30) UNIQUE NOT NULL, -- Flotte initiale : 2 camions/vans model VARCHAR(80), is_active BOOLEAN DEFAULT TRUE ); -- 2. EXPÉDITIONS (TOUT COMPRIS, PARITÉ 10:1:1, PARTENAIRES 10 MAD/KG) CREATE TABLE expeditions ( id SERIAL PRIMARY KEY, expedition_code VARCHAR(32) UNIQUE NOT NULL, direction VARCHAR(10) NOT NULL CHECK (direction IN ('EXPORT', 'IMPORT')), partner_role VARCHAR(20) NOT NULL DEFAULT 'NONE' CHECK (partner_role IN ( 'NONE', 'APPORTEUR', 'DISTRIBUTEUR' )), partner_name VARCHAR(100) NULL, partner_rate_per_kg DECIMAL(10, 2) DEFAULT 0.00, -- 10.00 MAD/kg ou 1.20 EUR/kg partner_commission_amount DECIMAL(10, 2) DEFAULT 0.00, sender_name VARCHAR(120) NOT NULL, sender_cin VARCHAR(30) NULL, sender_phone VARCHAR(30) NOT NULL, recipient_name VARCHAR(120) NOT NULL, recipient_phone VARCHAR(30) NOT NULL, origin_agency_id INTEGER NOT NULL REFERENCES agencies(id), -- Agence C ou Casa hub_agency_id INTEGER REFERENCES agencies(id) NULL, -- Hub Casablanca destination_agency_id INTEGER NOT NULL REFERENCES agencies(id), -- Agence B (FR/CH/MA) description TEXT, total_pieces INTEGER NOT NULL DEFAULT 1, is_forfait BOOLEAN DEFAULT FALSE, total_weight_kg DECIMAL(8, 3) NOT NULL DEFAULT 0, billed_price DECIMAL(10, 2) NOT NULL, -- 20 MAD/kg (Min 200 MAD <10kg) ou Forfait currency VARCHAR(3) NOT NULL CHECK (currency IN ('MAD', 'EUR', 'CHF')), payment_timing VARCHAR(20) NOT NULL CHECK (payment_timing IN ('PAYE_DEPART', 'PAYE_ARRIVEE')), is_paid_full BOOLEAN NOT NULL DEFAULT FALSE, -- Gate obligatoire : TRUE avant remise paid_at TIMESTAMP NULL, paid_agency_id INTEGER REFERENCES agencies(id) NULL, is_cancelled BOOLEAN DEFAULT FALSE, created_by INTEGER NOT NULL REFERENCES users(id), created_at TIMESTAMP DEFAULT NOW() ); -- 3. COLIS UNITAIRES (CHAQUE PIÈCE PHYSIQUE = 1 QR 100x150MM) CREATE TABLE colis ( id SERIAL PRIMARY KEY, expedition_id INTEGER NOT NULL REFERENCES expeditions(id), qr_code VARCHAR(40) UNIQUE NOT NULL, -- ex: 'EXP-2026-00814-1/4' piece_index INTEGER NOT NULL, current_agency_id INTEGER REFERENCES agencies(id) NULL, current_chauffeur_id INTEGER REFERENCES users(id) NULL, next_assigned_trip_id INTEGER NULL, -- Affectation auto si MANQUANT status VARCHAR(30) NOT NULL CHECK (status IN ( 'EN_AGENCE_ORIGINE', 'EN_TRANSIT_NATIONAL', 'AU_HUB_CASA', 'EN_TRANSIT_INTER', 'LIVRE_EN_AGENCE', 'LIVRE_AU_CLIENT', 'MANQUANT', 'SURPLUS', 'ANNULE' )), delivered_at TIMESTAMP NULL, delivered_by INTEGER REFERENCES users(id) NULL ); -- 4. VOYAGES (NAVETTE HUB & INTERNATIONAL 2X/MOIS) + AUDIT SCANS CREATE TABLE trips ( id SERIAL PRIMARY KEY, trip_code VARCHAR(32) UNIQUE NOT NULL, trip_scope VARCHAR(20) NOT NULL CHECK (trip_scope IN ('NATIONAL_HUB', 'INTERNATIONAL')), direction VARCHAR(10) NOT NULL CHECK (direction IN ('EXPORT', 'IMPORT')), chauffeur_id INTEGER NOT NULL REFERENCES users(id), vehicle_id INTEGER REFERENCES vehicles(id) NULL, departure_date DATE NOT NULL, status VARCHAR(20) NOT NULL CHECK (status IN ('OPEN', 'IN_TRANSIT', 'COMPLETED')) ); CREATE TABLE scan_events ( id SERIAL PRIMARY KEY, colis_id INTEGER NOT NULL REFERENCES colis(id), trip_id INTEGER REFERENCES trips(id) NULL, agency_id INTEGER REFERENCES agencies(id) NULL, scanned_by INTEGER NOT NULL REFERENCES users(id), event_type VARCHAR(30) NOT NULL, created_at TIMESTAMP DEFAULT NOW() ); |
| --- |


05  MÉTHODOLOGIE DE RÉALISATION, VERSION 2.0 & VALIDATION
| Figure 4 — Calendrier de réalisation sur 8 semaines : développement V1.0, pilote terrain au Hub Casablanca, sécurité et généralisation aux 21 agences. |
| --- |

| Période | Phase | Contenu & Livrables |
| --- | --- | --- |
| Semaines 1 à 3 | Développement V1.0 (MVP) | Développement complet : réseau 21 agences, 3 segments (Agence C → Hub Casa → Agence B), parité 10:1:1, commissions partenaires (10 MAD/kg), gate paiement 100 %, impression QR 100×150 mm et suivi site web public. |
| Semaines 4 à 6 | Pilote Terrain (Hub Casablanca) | Mise en production réelle au Hub de Casablanca (démarrage vierge Jour 1), tests sur les voyages bimensuels et ajustements continus de la logique métier avec les équipes terrain. |
| Semaine 7 | Sécurité & Audit Système | Durcissement serveur/pare-feu, audit strict des permissions RBAC, sauvegardes quotidiennes chiffrées et préparation des comptes des 20 autres agences. |
| Semaine 8 & Suite | Généralisation 21 Agences & V2.0 | Déploiement généralisé à pleine charge sur les 21 agences (14 MA, 6 FR, 1 CH) et lancement de la Version 2.0 (Flotte étendue au-delà de 2 camions, GPS temps réel, Gasoil, Planification voyages et Reporting CA). |

| ÉQUIPEMENTS AGENCES (À LA CHARGE DIRECTE DE KARIN) • Par agence équipée : 1 imprimante thermique directe 100×150 mm (popup navigateur standard) + 1 douchette code-barres 2D QR USB + rouleaux d'étiquettes 100×150 mm. • Chauffeurs : Smartphones Android/iOS existants (scan caméra via l'application web mobile). |
| --- |

Fait en deux exemplaires originaux. Par leur signature ci-dessous, les parties approuvent l'intégralité des spécifications fonctionnelles, techniques et du planning de déploiement du présent Cahier des Charges V1.0.
| Pour le Client — KARIN EXPRESS | Pour le Prestataire — SMARTDEX |
| --- | --- |
| Nom & Fonction : _________________________________ Date : ___________________________________________ Signature & Cachet : | Nom & Fonction : Diyae-Eddine Sayakoul (SmartDex) Date : ___________________________________________ Signature & Cachet : |
