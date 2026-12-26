# Graph Report - erp-karim  (2026-12-26)

## Corpus Check
- 213 files · ~54,888 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .example 2, .lock 1)

## Summary
- 1256 nodes · 2936 edges · 82 communities (35 shown, 47 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 206 edges (avg confidence: 0.94)
- Token cost: unavailable (host agent usage was not exposed)

## Community Hubs (Navigation)
- Parcel Registration Interface
- Navigation and Pricing Interface
- Frontend Authentication
- Agencies and Clients Interface
- Client Backend
- Pricing Configuration and Concurrency
- Frontend Build Dependencies
- Parcel Readonly Administration
- Parcel Business Services
- Database Models and Migrations
- Product Requirements and Workflows
- Parcel Workflow Tests
- Account Management Interface
- Backend Session Authentication
- Parcel Data Models
- Account Management Endpoints
- Agency Backend Endpoints
- Django Runtime Settings
- Django Application Configuration
- Backend Serialization Dependencies
- Vehicle Backend
- Vehicle Management Interface
- Account Password Reset
- Parcel Mutation Endpoints
- Django Admin Integration
- TypeScript Compiler Configuration
- Parcel Pricing and Validation
- Price Finalization Tests
- Agency Model Validation
- Agency API Tests
- Role Based Permissions
- CSRF and Reset Endpoints
- Authentication Tests
- User Admin Forms
- Parcel Admin Tests
- Account Validation Safeguards
- Client Admin Display
- Partner Migration Tests
- Initial Schema Migrations
- Client API Tests
- Parcel Visibility and Listing
- Parcel Label Encoding
- User Creation Manager
- Parcel Quote Serialization
- Vehicle API Tests
- User Admin Tests
- Account Management Tests
- Scoped Account Tests
- Parcel Permission Serialization
- Client Admin Tests
- Temporary Upload Cleanup
- Parcel Image Endpoints
- Agency Partner Transfer
- API Health Endpoint
- Globe Visual Asset
- Document Visual Asset
- Next.js Visual Asset
- Vercel Visual Asset
- Window Visual Asset
- Backend Package Metadata

## God Nodes (most connected - your core abstractions)
1. `User` - 63 edges
2. `Agency` - 45 edges
3. `ParcelFlowTests` - 38 edges
4. `RoleGuard()` - 37 edges
5. `ParcelRegistration()` - 37 edges
6. `react` - 35 edges
7. `errorMessage()` - 27 edges
8. `AccountManagementPage()` - 26 edges
9. `apiRequest()` - 25 edges
10. `ParcelEdit()` - 24 edges

## Surprising Connections (you probably didn't know these)
- `Persisted label emission and Agent edit lock` --semantically_similar_to--> `Printed payment and parcel emission snapshot`  [INFERRED] [semantically similar]
  docs/parcel-registration.md → backend/app/shipments/templates/shipments/label.html
- `Server confirmed operational actions and permissions` --semantically_similar_to--> `HttpOnly JWT cookies with CSRF and coordinated refresh`  [INFERRED] [semantically similar]
  frontend/DESIGN.md → README.md
- `Seven step Agent parcel registration` --conceptually_related_to--> `Global client directory and duplicate suggestions`  [INFERRED]
  docs/parcel-registration.md → frontend/README.md
- `Full cash payment gate before final handover` --conceptually_related_to--> `Atomic full cash collection`  [INFERRED]
  graphify-out/converted/Karin_Express_Cahier_des_Charges_Final_V1_3733bfee.md → docs/parcel-registration.md
- `Read only Django parcel administration` --conceptually_related_to--> `ADMIN AGENT DRIVER business roles`  [INFERRED]
  docs/parcel-admin.md → README.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Atomic parcel price payment and evidence registration** — docs_parcel_registration_parcel_registration, docs_parcel_registration_price_finalization, docs_parcel_registration_atomic_payment, docs_parcel_registration_evidence_photos, docs_parcel_registration_optimistic_concurrency [EXTRACTED 1.00]

## Communities (82 total, 47 thin omitted)

### Community 0 - "Parcel Registration Interface"
Cohesion: 0.05
Nodes (88): Page(), Page(), Page(), StatusBadge(), TableSkeleton(), AutomaticPrice(), ClientPicker(), create() (+80 more)

### Community 1 - "Navigation and Pricing Interface"
Cohesion: 0.06
Nodes (51): Page(), Page(), Page(), AdminLayout(), Page(), Page(), Page(), Page() (+43 more)

### Community 2 - "Frontend Authentication"
Cohesion: 0.06
Nodes (40): nextConfig, ForgotPasswordPage(), metadata, ForgotPasswordForm(), submit(), geist, metadata, RootLayout() (+32 more)

### Community 3 - "Agencies and Clients Interface"
Cohesion: 0.06
Nodes (47): AgenciesPage(), closeConfirmation(), closePanel(), loadDetail(), onKey(), openDetail(), rowClick(), setActive() (+39 more)

### Community 4 - "Client Backend"
Cohesion: 0.10
Nodes (14): ClientAdminForm, Meta, Client, normalize_phone(), normalize_space(), ClientListSerializer, Meta, ClientSerializer (+6 more)

### Community 5 - "Pricing Configuration and Concurrency"
Cohesion: 0.09
Nodes (8): PricingConfiguration, Meta, PricingConfigurationSerializer, Meta, PricingTests, PricingConfigurationView, PricingPreviewView, ParcelConcurrencyTests

### Community 6 - "Frontend Build Dependencies"
Cohesion: 0.07
Nodes (34): eslintConfig, dependencies, next@16.5.3, react@19.3.1, react-dom@19.3.1, devDependencies, babel-plugin-react-compiler@1.0.0, eslint@^10 (+26 more)

### Community 7 - "Parcel Readonly Administration"
Cohesion: 0.09
Nodes (8): CashPaymentInline, LabelIssuanceInline, ParcelAdmin, ParcelEventInline, ParcelImageInline, ParcelRecordInline, ReadOnlyMixin, ParcelPermission

### Community 8 - "Parcel Business Services"
Cohesion: 0.11
Nodes (12): Migration, actor_name(), agency_snapshot(), apply_details(), can_collect(), city_prefix(), client_snapshot(), collect_cash() (+4 more)

### Community 9 - "Database Models and Migrations"
Cohesion: 0.08
Nodes (10): Migration, Migration, Migration, Migration, Migration, Migration, Migration, Migration (+2 more)

### Community 10 - "Product Requirements and Workflows"
Cohesion: 0.08
Nodes (29): Printed payment and parcel emission snapshot, 100 by 150 mm thermal parcel label, Session authorized private evidence photos, Read only Django parcel administration, Atomic full cash collection, Transactional private parcel evidence photos, Persisted label emission and Agent edit lock, Version checks and idempotent submission keys (+21 more)

### Community 12 - "Account Management Interface"
Cohesion: 0.12
Nodes (24): Page(), Page(), AccountManagementPage(), activate(), cancelCloseWarning(), close(), finishClose(), generateLink() (+16 more)

### Community 13 - "Backend Session Authentication"
Cohesion: 0.10
Nodes (10): InactiveAgencySessionTests, AgencyInactive, CookieJWTAuthentication, LoginThrottle, LoginView, MeView, RefreshThrottle, RefreshView (+2 more)

### Community 14 - "Parcel Data Models"
Cohesion: 0.13
Nodes (8): PaymentStateFilter, CashPayment, LabelIssuance, ParcelEvent, Meta, ParcelImage, TrackingCounter, Meta

### Community 15 - "Account Management Endpoints"
Cohesion: 0.13
Nodes (15): AccountActivationView, AccountDetailView, AccountListCreateView, AccountPagination, AdminResetThrottle, AgentActivationView, AgentDetailView, AgentListCreateView (+7 more)

### Community 16 - "Agency Backend Endpoints"
Cohesion: 0.12
Nodes (8): AgencySerializer, Meta, AgencyActivationView, AgencyDetailView, AgencyListCreateView, AgencyPagination, AgencyPermission, AgencyQuerysetMixin

### Community 17 - "Django Runtime Settings"
Cohesion: 0.11
Nodes (3): env_list(), required_env(), main()

### Community 18 - "Django Application Configuration"
Cohesion: 0.09
Nodes (7): AgenciesConfig, BillingConfig, ClientsConfig, NotificationConfig, ShipmentsConfig, TransportConfig, UsersConfig

### Community 19 - "Backend Serialization Dependencies"
Cohesion: 0.14
Nodes (6): Migration, StrictDecimalField, EventSerializer, Meta, PaymentSerializer, Meta

### Community 20 - "Vehicle Backend"
Cohesion: 0.13
Nodes (9): Vehicle, Meta, VehicleSerializer, Meta, VehicleDatabaseTests, VehicleActivationView, VehicleDetailView, VehicleListCreateView (+1 more)

### Community 21 - "Vehicle Management Interface"
Cohesion: 0.15
Nodes (17): fieldError(), initialFilters, message(), trapTab(), VehiclesPage(), closeConfirmation(), closePanel(), loadDetail() (+9 more)

### Community 22 - "Account Password Reset"
Cohesion: 0.13
Nodes (9): AccountResetView, AgentResetView, DriverResetView, PublicResetRequestView, ResetRequestSerializer, User, Meta, Role (+1 more)

### Community 23 - "Parcel Mutation Endpoints"
Cohesion: 0.20
Nodes (7): Conflict, CancelView, CollectView, IssueLabelView, LabelView, ParcelAPI, ParcelDetailView

### Community 25 - "TypeScript Compiler Configuration"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 26 - "Parcel Pricing and Validation"
Cohesion: 0.16
Nodes (12): calculate_preview(), money(), Parcel, Meta, Status, checked_images(), confirmed_quote(), fingerprint() (+4 more)

### Community 30 - "Role Based Permissions"
Cohesion: 0.31
Nodes (5): PricingPreviewPermission, IsAdmin, IsAgent, IsDriver, RolePermission

### Community 31 - "CSRF and Reset Endpoints"
Cohesion: 0.16
Nodes (7): PublicResetCheckView, PublicResetConfirmView, user_for_reset(), clear_tokens(), CsrfAPIView, CsrfView, LogoutView

### Community 33 - "User Admin Forms"
Cohesion: 0.15
Nodes (5): EmailUserChangeForm, Meta, EmailUserCreationForm, Meta, UserAdmin

### Community 35 - "Account Validation Safeguards"
Cohesion: 0.18
Nodes (5): lock_admins(), protect_admin_change(), ScopedAccountSerializer, AccountSerializer, Meta

### Community 36 - "Client Admin Display"
Cohesion: 0.18
Nodes (3): ClientAdmin, country_label(), CountryFilter

### Community 38 - "Initial Schema Migrations"
Cohesion: 0.22
Nodes (4): Migration, Migration, Migration, Migration

### Community 40 - "Parcel Visibility and Listing"
Cohesion: 0.20
Nodes (6): ParcelListSerializer, Meta, visible_parcels(), ImageDetailView, ParcelListCreateView, ParcelPagination

### Community 43 - "Parcel Quote Serialization"
Cohesion: 0.28
Nodes (4): PricingPreviewSerializer, ParcelInputSerializer, quote_response(), ParcelQuoteView

### Community 48 - "Parcel Permission Serialization"
Cohesion: 0.33
Nodes (3): ParcelSerializer, Meta, can_edit()

### Community 51 - "Parcel Image Endpoints"
Cohesion: 0.50
Nodes (3): ParcelImageSerializer, Meta, ImageUploadView

## Ambiguous Edges - Review These
- `Sidebar only French operational application shell` → `AppShell role navigation and implemented destinations`  [AMBIGUOUS]
  frontend/README.md · relation: conceptually_related_to

## Knowledge Gaps
- **16 isolated node(s):** `erp-karim-backend`, `Administrator issued account setup links`, `Same origin Next.js to Django API proxy`, `Unexecuted production hardware and accessibility checks`, `Installed Next.js guides and agent workflow` (+11 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 411 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **47 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `Account Password Reset` to `Client Backend`, `Pricing Configuration and Concurrency`, `Parcel Business Services`, `Database Models and Migrations`, `Parcel Workflow Tests`, `Backend Session Authentication`, `Parcel Data Models`, `Account Management Endpoints`, `Backend Serialization Dependencies`, `Django Admin Integration`, `Agency Model Validation`, `Agency API Tests`, `Role Based Permissions`, `CSRF and Reset Endpoints`, `Authentication Tests`, `User Admin Forms`, `Parcel Admin Tests`, `Account Validation Safeguards`, `Client API Tests`, `User Creation Manager`, `Vehicle API Tests`, `User Admin Tests`, `Account Management Tests`, `Scoped Account Tests`, `Client Admin Tests`, `Parcel Image Endpoints`?**
  _High betweenness centrality (0.080) - this node is a cross-community bridge._
- **Are the 37 inferred relationships involving `User` (e.g. with `AgencyApiTests` and `AgencyPartnerTests`) actually correct?**
  _`User` has 37 INFERRED edges - model-reasoned connections that need verification._
- **What connects `erp-karim-backend`, `Administrator issued account setup links`, `Same origin Next.js to Django API proxy` to the rest of the system?**
  _16 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Parcel Registration Interface` be split into smaller, more focused modules?**
  _Cohesion score 0.05195362816659511 - nodes in this community are weakly interconnected._
- **Why does `Agency` connect `Agency Model Validation` to `Client Backend`, `Pricing Configuration and Concurrency`, `Parcel Business Services`, `Database Models and Migrations`, `Parcel Workflow Tests`, `Backend Session Authentication`, `Parcel Data Models`, `Agency Backend Endpoints`, `Backend Serialization Dependencies`, `Parcel Mutation Endpoints`, `Django Admin Integration`, `Agency API Tests`, `Role Based Permissions`, `Authentication Tests`, `Parcel Admin Tests`, `Account Validation Safeguards`, `Client API Tests`, `Parcel Visibility and Listing`, `Parcel Quote Serialization`, `Vehicle API Tests`, `User Admin Tests`, `Account Management Tests`, `Scoped Account Tests`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Are the 21 inferred relationships involving `Agency` (e.g. with `AgencySerializer` and `AgencyApiTests`) actually correct?**
  _`Agency` has 21 INFERRED edges - model-reasoned connections that need verification._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Sidebar only French operational application shell` and `AppShell role navigation and implemented destinations`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
## Graph Health

The extraction diagnostic flagged 313 dangling-endpoint edges and 72 same-endpoint relationship collapses in the default undirected graph. Missing-endpoint edges and self-loops: 0. See `graph_health.json` for the diagnostic details. Unresolved references and collapsed relations limit completeness; inferred or ambiguous relationships are labeled in the graph.

## Generation Notes

- Token usage and monetary cost: unavailable. The host agent tools did not expose usage; generated zero token counters are placeholders, not measured totals. AST extraction uses no LLM.
- `graphify-out/` was written into the working tree and is currently untracked. You can add it to `.gitignore` or commit the outputs your team should share. See https://docs.graphify.com/guides/team-workflows.

- Snapshot freshness: frontend source edits appeared during generation. Those files were left unstamped in the manifest so the next `/graphify . --update` re-extracts them; new filter components will also be detected.
