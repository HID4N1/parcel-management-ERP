DESIGN(1)
Karim Express ERP — Instructions for development LLMs

How to use this file

Read this file before creating or modifying user-facing layouts, components, styles, copy or motion. Treat it as implementation guidance, never as copy to display in the product.

Follow the current user request, applicable AGENTS.md files and existing architecture. Reuse components and centralized tokens. Do not introduce business features to complete a visual composition. This document governs presentation; backend business rules and permissions remain authoritative.

Build each feature end to end with its finished interface from the start. A small MVP scope still requires a usable, consistent, responsive interface. Avoid a separate redesign phase by establishing reusable patterns before duplicating screens.

Product and design intent

Build a practical ERP for parcel registration, labels, transport, reception, payment and handover. Help staff identify a parcel, understand its current state and complete the next authorized action accurately.

Retain the website's navy, white and burnt-orange identity, with compact operational layouts. Prioritize legibility, scanning, clear amounts and predictable interactions. Use available space for useful records rather than oversized headings or decoration.

The business roles are ADMIN, AGENT and DRIVER. Partner status is an is_partner boolean on an agency. Agent screens may show derived agency partner context, labelled “Agence partenaire”. It grants no additional permissions. There is no separate partner role or dashboard. Each agent belongs to one agency; multiple agents may belong to an agency. A hub flag does not grant additional access unless a later business decision explicitly authorizes it.

Design around the current MVP. Do not create commission screens, advanced analytics, public tracking or other deferred features without a request.

Required visual constraints

Avoid	Implement instead
Marketing heroes and oversized introductions	Compact page title, useful context and primary action
Arrows appended to every button	Clear action labels; directional icons for navigation where needed
Decorative dots between words	Spacing, line breaks and semantic lists
Eyebrows and pills above headings	Direct headings; compact context only when necessary
Cream page or card backgrounds	White surfaces and restrained cool-neutral interaction states
Italic headline accents or decorative serif fonts	Consistent Geist typography
Sparkles, gradients, glows and decorative photography	Meaningful icons and task-focused content
Everything enclosed in cards	Tables, open form sections, rows and neutral dividers
Colored left borders	Clear titles, icons and neutral grouping
Decorative section numbering	Descriptive headings; numbered steps only for an actual sequence
Pulsing indicators or animated counters	Static, explicitly labelled states
Three icon cards added to fill a row	Only information and actions needed by the workflow
Made-up statistics or sample operational records in production	Verified API data and honest empty states
Scroll reveals or page entrance animations	Immediately visible content
Vague promotional copy, including “quiet” and “real”	Concrete operational instructions
Large empty areas and oversized controls on desktop	Consistent spacing and comfortable operational density

Short labels and status text are appropriate. Prose should use complete, useful sentences. Status badges and numbered workflow steps are functional exceptions to the website's decorative-pattern restrictions.

Palette and tokens

Centralize colors in the existing styling system. Use semantic tokens rather than scattered literals. Extend the existing setup instead of adding another styling framework.

Token	Value	Usage
brand-navy	#0B1B32	Primary text, navigation and headings
brand-off-white	#F7F4EE	Light logo/foreground treatment on navy only; never a page or card background
brand-orange	#C45123	Primary action and restrained active accents
brand-orange-hover	#A9431C	Primary-action hover
surface	#FFFFFF	Pages, forms, menus and drawers
surface-muted	#F5F7FA	Table headers, hover states and subtle grouping
text-secondary	#526071	Supporting information
border	#D9DEE5	Dividers and decorative boundaries
control-border	#7C8796	Input boundaries where a stronger visible edge is needed
focus	#1D4ED8	Visible keyboard focus
success / success-surface	#166534 / #F0FDF4	Confirmed successful outcomes
warning / warning-surface	#92400E / #FFFBEB	Attention or pending resolution
danger / danger-surface	#B91C1C / #FEF2F2	Errors and destructive actions
info / info-surface	#1E40AF / #EFF6FF	Informational feedback

Use orange selectively. Reserve red for errors and destructive actions, not routine inactive records. Semantic pale backgrounds are allowed for bounded feedback and badges, not whole page themes.

Check contrast in actual rendered combinations: normal text at least 4.5:1; large text and essential UI boundaries at least 3:1 where applicable. Neutral divider color is not automatically sufficient for an input boundary. Never communicate a state using color alone.

Typography and density

Use Geist for the French interface. Retain existing font setup where possible; do not add decorative typefaces. If Arabic is requested later, use Noto Sans Arabic with appropriate line height.

Element	Starting size	Weight
Page title	24px mobile / 28px desktop	600–700
Section or drawer title	18–20px	600
Body and form values	14–16px	400
Input text on mobile	16px minimum	400
Table cells	14px	400–500
Buttons, navigation and labels	14px	500–600
Supporting text and metadata	12–13px	400–500

Use body line height around 1.45–1.6. Do not shrink essential content into metadata sizing. Use tabular numerals for money, weights, counts and dates. Tracking codes may use a readable monospace treatment; preserve exact characters.

Align amounts to the end of columns and include currency. Show weight units. Use consistent locale formatting, not manual string assembly. Zero is a valid value; missing values use a neutral dash or explicit unavailable label, never a misleading zero.

Application shell

Use a sidebar-only application shell across Admin, Agent and Driver. On desktop, keep the 240px navy sidebar visible for the full viewport height, with ColisDex branding at the top, agency context directly below it where applicable, role-based navigation in the independently scrolling middle, and the user's name, role and a visible red logout button at the bottom. Do not display the user's email in the sidebar. Keep account controls reachable while navigation scrolls. There is no top bar or reserved header spacing; the white main work area begins at the top of the available space. Show the current destination through text weight and a restrained background, plus aria-current; avoid a colored left border.

Keep the main work area white. Show the user menu and agency context where relevant. Do not expose unavailable modules as working navigation items. Navigation follows role permissions; backend authorization still applies to every request.

On mobile, use the same sidebar content in an accessible navigation drawer. Place a compact menu button in each page's heading area without covering the title or primary action. Do not add a full-width shell header. Include keyboard support, Escape handling, focus trapping and focus restoration. Keep account controls reachable while navigation scrolls.

Use one H1 per page. Page headers contain the title, optional short explanation and one primary action. Place search and filters near the records they affect. Use breadcrumbs only when hierarchy helps users return from a detail page.

Do not add a marketing footer, floating WhatsApp button, language switcher or photographic hero to the ERP shell unless requested.

Layout and spacing

Use the spacing scale 4, 8, 12, 16, 24, 32 and 48px. Start with page padding of 16px mobile, 24px tablet and 32px desktop. Use 24–32px between major page groups and 16–24px within forms.

Operational tables may use the available workspace width. Do not inherit the website's universal 1200px container. Keep standalone forms near 640–800px where practical. Use a maximum width for reading-heavy detail content when it improves legibility.

Start with 8px control radius and 10–12px panel radius. Use neutral borders; reserve subtle shadows for elevated menus, drawers and dialogs. Avoid nested cards.

Use existing breakpoints. Otherwise start near 768px and 1024px, adapting when content becomes cramped. Support 320px-wide screens without horizontal page overflow. Necessary table scrolling belongs inside the table container.

Tables, search and filters

- Use semantic tables on desktop with clear headings and a restrained header background.
- Start with rows around 48–56px high. Allow long addresses and names to wrap; do not hide essential content behind permanent truncation.
- Keep primary identification near the start and actions at the end. Use an explicit detail/edit link or button rather than making an ambiguous whole row clickable.
- Show only decision-relevant columns. Put secondary information in details or a drawer.
- Provide labelled search, a clear-search control and only useful filters. Debounce text search and discard stale responses.
- Reset pagination when filters change. Preserve useful list state when returning from details; use URL parameters where consistent with the project.
- Display accurate counts from the API. Never calculate a global total from the current page.
- Provide accessible pagination and preserve useful data while a refresh is pending.
- Use stable loading placeholders that resemble the final rows. Do not replace the entire shell with a spinner.
- For mobile, use a focused row layout or contained horizontal table scrolling according to the task. Keep identity, status and actions accessible. Never hide all actions behind hover.
- Selection and bulk actions belong only to explicitly requested workflows.

Forms and drawers

Use a side drawer for short create/edit tasks such as agencies. Start near 480–560px wide on desktop and use the available width on mobile. Longer operational workflows can use a dedicated page. Do not force every task into a modal.

Use visible labels, clear required/optional indicators and examples only where they help. Place related fields together. Use one column on mobile and no more than two form columns on desktop unless the content justifies it. Use an appropriate input type without excluding valid international names, addresses or phone formats.

Validate obvious errors locally and display backend field errors beside the relevant controls. Connect help/error text with aria-describedby and mark invalid inputs. Keep values after failure. Focus the first invalid field or an error summary after submission.

Use explicit labels such as “Créer l’agence” and “Enregistrer les modifications”. Disable repeated submission while pending and keep button width stable. Close a form only after confirmed success or deliberate cancellation. Ask before discarding meaningful unsaved changes, using askConfirmation; guard links with guardLinkClick. Do not use window.confirm or window.alert. Closing or reloading the browser tab can only show the browser's own prompt.

Drawer/dialog footers must remain reachable, respect safe areas and not cover the last field. Trap focus only while a modal surface is open; restore focus to the trigger when closed.

Actions and confirmation

Use one dominant orange primary action per task. Secondary actions use navy text with a neutral outline or a clear text button. Destructive actions use explicit wording and danger styling.

Start with 40–44px control height on desktop and at least 44px touch targets on mobile. Compact table icons need adequate hit areas, accessible names and tooltips where useful. Never use a tooltip as the only label for essential information.

Use links for navigation and buttons for actions. Do not nest controls. Activation controls need a visible label and pending state. Confirm consequential deactivation with the affected agency/account name and a concrete explanation of its effect.

Do not show deletion where only deactivation is supported. Hide actions the role can never perform. For temporarily unavailable actions, explain the prerequisite rather than presenting an unexplained disabled button.

Status and operational information

Use compact text-labelled badges for state. Define mappings centrally per domain; do not invent business statuses to fill the UI. Differentiate parcel progress, payment status and record activation rather than conflating them.

Use neutral styling for inactive reference records, green for confirmed success, amber for attention and red for errors or blocking problems. Include wording and, when useful, an icon. Never show status as a colored dot alone.

When parcel workflows are implemented, show tracking identity, origin/destination, current location, payment state and the next authorized action clearly. History must come from recorded events. UI restrictions must reflect backend rules; a hidden edit button is not enforcement of a print lock.

Keep financial and handover confirmation wording precise. Display the actual backend amount and currency. Never claim an action succeeded before the server confirms it. Avoid optimistic updates for payments, printing locks, reception and delivery.

Required interface states

State	Required behavior
Initial loading	Stable page shell and appropriately sized placeholders; announce loading accessibly
Refreshing	Preserve existing content with a subtle pending indicator; prevent stale responses replacing newer data
Empty dataset	Explain that no records exist; show a create action only for authorized users
No search results	Show active criteria and an easy way to clear them
Validation failure	Keep input, show actionable field errors and move focus appropriately
API/network failure	Explain the failed action; offer a useful retry and preserve recoverable work
Submission pending	Prevent duplicate submission and indicate the action in progress
Success	Update the affected content and confirm with a success pop-up
Session expired	Explain the need to reconnect; preserve a safe authorized return destination
Forbidden/inactive agency	Explain access is unavailable; offer logout or a valid destination without leaking records
Not found	Distinguish a missing record from a server failure without disclosing unauthorized data

Show alerts as pop-ups, using Popup from src/components/ui/popup.tsx. Do not add inline alert banners or a second notification system.

- Use the success, error, warning or info tone. Successes close by themselves; other tones stay until dismissed or resolved.
- Put recovery actions such as “Réessayer” in the pop-up. When a failed load leaves the page empty, set dismissible to false so the retry cannot be lost.
- Pass onClose to clear the state that rendered the pop-up, so the same message can appear again.
- Render each message once, even when a panel and its confirmation dialog share the same error.

Keep these on the page instead:

- Field errors, beside their field. A pop-up may summarize a failed submission but never replaces them.
- Errors tied to one item or to live input, such as a failed photo upload or a price calculation updated while typing.
- Lasting conditions the user must keep seeing, such as a price locked after payment or a required financial follow-up.
- Full-page states, such as an inactive agency.

Popup already announces its message to assistive technology; avoid additional announcements for the same event. Never display raw tracebacks, token values or internal implementation details.

Dashboards and MVP scope

Show useful actions and verified data only. During the authentication smoke test, dashboards contain the role title, user name/email, agency context where available and logout. Do not fabricate KPI cards or fill unfinished screens with charts.

As features are delivered, prioritize actionable records such as parcels awaiting reception over decorative totals. Add a metric only when its definition, data source, permission scope and destination are clear.

Finish each requested feature's backend and frontend together. Do not treat API completion, unconnected forms or a static screenshot as a finished feature.

Language, accessibility and motion

The MVP interface is French. Keep code identifiers in English. Follow the existing copy organization; if localization already exists, use it. Do not implement English/Arabic interfaces or a locale system solely because the public website has three languages.

Write direct operational labels using “agence”, “agent”, “chauffeur” and other confirmed terms consistently. Preserve user-entered text. If Arabic is added later, support RTL using logical CSS properties and isolate tracking codes, phone numbers and email addresses where needed.

Target accessible interaction consistent with WCAG 2.2 AA. Use semantic landmarks, ordered headings, a skip link, visible focus, keyboard access and accessible names. Ensure focused controls are not obscured by sticky bars. Label switches and announce their state. Test drawers, menus, dialogs and validation without a pointer.

Keep all content visible immediately. Use brief 150–200ms transitions for hover, focus and drawers when useful. Respect reduced-motion preferences. No hero reveals, scroll animations, splash screens or artificial loading delays.

Icons, logos and dependencies

Use approved company logos from existing assets with suitable contrast and proportions. Use a text brand when approved assets are unavailable. Do not invent or regenerate branding.

Use one existing icon family and consistent sizes, usually 16–20px. Icons support labels rather than replacing necessary wording. Photography is unnecessary for operational screens. Parcel evidence images belong only to requested workflows with appropriate private access.

Reuse existing UI primitives, styling tools and libraries. Do not introduce a component library, animation framework or form abstraction without a concrete need. Prefer a small shared set: buttons, inputs, select, checkbox/switch, badge, table, pagination, drawer/dialog and feedback states. Extract shared patterns when they are used; avoid building an unused design-system application.

Agency screen reference

For the first complete management feature:

- Header: “Agences”, optional concise context and “Ajouter une agence” for Admin.
- Toolbar: name/city search, country, hub and active filters as supported by the API.
- Table: name, country, city, phone, hub and activation, with a clear edit action.
- Drawer: name, country, city, address, optional phone, hub and activation fields, following the approved API contract.
- Deactivation: explain the actual effect on agent operational access and preserve historical relationships.
- Responsive layout and all required states must be finished before proceeding to another feature.

Do not seed unverified company addresses, phone numbers or agencies for visual completeness. Development fixtures must remain clearly isolated from production.

Completion and review

Before declaring a feature complete:

- Verify the authorized workflow from the interface through the API and database.
- Review desktop and mobile composition, including representative widths of 320px, 390px, 768px, 1024px and 1440px.
- Inspect long names, addresses, tracking numbers and large monetary values.
- Verify loading, empty, no-results, error, validation, pending and success states.
- Check keyboard use, focus restoration, contrast, zoom/reflow and reduced motion.
- Confirm role restrictions, direct-route access and backend data scoping.
- Confirm displayed statuses, amounts and success messages reflect server responses.
- Run relevant backend checks/tests and frontend lint, type and build checks. Add tests for consequential behavior, not purely decorative details.
- Report visual/browser checks accurately as passed, failed or blocked. Never claim that an unperformed review passed.

Keep changes within the requested feature. Polish the interface now while preserving the agreed MVP scope.
