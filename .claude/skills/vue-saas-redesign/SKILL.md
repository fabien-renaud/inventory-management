---
name: vue-saas-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a left vertical sidebar replacing the top navigation bar, a consistent spacing scale and a polished professional look. Use whenever the user asks to redesign, restyle, modernize or polish a Vue app, move navigation to a sidebar or side menu, replace a top nav or tab bar, fix inconsistent spacing, or make a dashboard "look like a real SaaS product", even if they do not name every one of these.
---

# Vue 3 SaaS redesign

Turn an existing Vue 3 app into a sidebar-based SaaS interface. This is a visual and layout change: routes, data loading, filters, i18n, emitted events and modals must behave exactly as before. A redesign that loses a feature is a failure however good it looks.

Follow the project's own instructions (CLAUDE.md) for who edits `.vue` files, palette, icons and language. Where they define colors or rules, they win over the defaults below.

## 1. Inventory before editing

Read the root component, the router, every view and component, and any global stylesheet. Write down:

- Every navigation destination, including hardcoded labels and links that bypass i18n
- Everything else in the header (logo, language switcher, profile menu, notifications) and what each opens
- Global classes that views depend on (`.card`, `.stat-card`, `.badge`, table styles)
- Anything coupled to the header height: `top: 70px`, `calc(100vh - ...)`, sticky bars, dropdown positions
- Breakpoints and print styles

This list is the checklist for verification. Take "before" screenshots of every route if a browser tool is available.

## 2. Define tokens first

Spacing looks inconsistent when each component picks its own values, so define the scale once as CSS custom properties in the global styles and use only these.

```css
:root {
  --space-1: 0.25rem;  --space-2: 0.5rem;  --space-3: 0.75rem;
  --space-4: 1rem;     --space-5: 1.5rem;  --space-6: 2rem;

  --radius-sm: 6px;    --radius-md: 10px;
  --shadow-sm: 0 1px 2px rgb(15 23 42 / 0.05);
  --shadow-md: 0 4px 12px rgb(15 23 42 / 0.08);

  --color-bg: #f8fafc;       --color-surface: #ffffff;
  --color-border: #e2e8f0;   --color-text: #0f172a;
  --color-muted: #64748b;    --color-accent: #2563eb;
  --color-accent-soft: #eff6ff;

  --sidebar-width: 15rem;    --sidebar-width-collapsed: 4rem;
}
```

Reuse the app's existing palette when it has one; the goal is consistency, not a rebrand.

## 3. Build the shell

```
+-----------+--------------------------------+
| brand     | context bar (filters), sticky  |
|           +--------------------------------+
| nav links | page content                   |
|           |                                |
| user area |                                |
+-----------+--------------------------------+
```

```css
.app { display: grid; grid-template-columns: var(--sidebar-width) minmax(0, 1fr); min-height: 100vh; }
.sidebar { position: sticky; top: 0; height: 100vh; display: flex; flex-direction: column; }
.sidebar-nav { flex: 1; overflow-y: auto; }
```

`minmax(0, 1fr)` matters: with plain `1fr`, a wide table stretches the whole page instead of scrolling inside its container.

- Extract the sidebar into its own component (`AppSidebar.vue`) and drive links from one array (`{ to, labelKey, icon }`) so adding a page is a one-line change.
- Use `router-link` active classes (`exact-active-class` for `/`) instead of comparing `$route.path` by hand. Mark the active item with a soft accent background; remove underline indicators designed for horizontal tabs.
- Give each link an inline SVG icon of one consistent style and size. Do not add an icon or UI library unless the project already has one or the user asks.
- Keep page-level controls such as filters in a bar at the top of the content column, now `top: 0`. They are not navigation and do not belong in the sidebar.
- Put profile and language controls at the bottom of the sidebar. Their dropdowns were built to open downward from a top-right header, so change them to open upward and left-aligned, and check they are not clipped by `overflow`.
- Below about 1024px collapse to icons only (with `title` and `aria-label`); below about 768px make it an off-canvas drawer with a toggle button that closes on navigation and on Escape.

## 4. Polish the content

Restyle shared classes in the global stylesheet first, since every view inherits them, then remove per-view overrides that fight them.

- Page header: one title size, one subtitle style, same bottom margin on every page
- Cards: same padding, radius and border everywhere; separate with grid or flex `gap`, not ad hoc margins
- Tables: consistent cell padding, muted header row, hover state, numbers aligned for comparison
- Controls: same height and radius for inputs, selects and buttons; visible `:focus-visible` ring
- States: loading, empty and error look intentional on every view
- Hierarchy comes from size, weight and spacing; use color for status and the active item. Avoid gradients and heavy shadows.

Keep class names that views and scripts rely on. Rename only if every usage is updated.

## 5. Verify

1. Run the production build.
2. Visit every route at 1440px, 900px and 390px wide. Check: no horizontal page scroll, correct active item, no overlapped or clipped content.
3. Exercise everything from the inventory list: filters, dropdowns, modals, language switch (longer or non-Latin labels must fit the sidebar).
4. Check the browser console for new errors and warnings.

If no browser tool is available, say which checks were not done; a successful build does not show that a layout works.

Report what changed, anything from the inventory that now behaves differently, and any view left unpolished.
