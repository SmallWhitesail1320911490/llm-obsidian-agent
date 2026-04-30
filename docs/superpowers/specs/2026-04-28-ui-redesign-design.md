# UI Redesign Design

## Goal

Turn the current page into a cleaner local learning workbench. The app should feel like a focused productivity tool: session navigation on the left, reading-first chat in the center, and a stable system inspector on the right.

## Layout

- The viewport is fixed to one app shell with no document-level scrolling.
- The left session rail scrolls independently, while its brand and actions remain visible.
- The center chat column scrolls only the message stream; the title and composer stay anchored.
- The right status panel remains fixed in the three-column layout and becomes a normal section on small screens.

## Visual Direction

- Use a Linear/Notion-inspired neutral surface system: white canvas, soft gray borders, restrained accent color, compact information density.
- Keep the deep teal accent only for high-value actions and the user's message bubble.
- Improve session rows, message blocks, status cards, focus states, and responsive behavior without changing backend behavior.

## Verification

- Run frontend tests and production build.
- Reload the local app and verify the page responds at `http://127.0.0.1:5174/`.
