---
name: techdocforge-mermaid-diagrams
description: "Use when creating or improving TechDocForge Mermaid diagrams, choosing workflow-specific layouts and colors, or changing PNG rendering, preview, or export."
---

# Professional Mermaid Diagrams

Use this workflow when changing Mermaid prompts, rendering, preview, or export.

1. Keep diagrams focused on one purpose. Include only source-supported components, actors, steps, and relationships; do not infer missing details.
2. When a relevant reference diagram is available, identify the layout, grouping, shapes, and color meanings that help explain its workflow. Reuse those conventions where they fit the new workflow and the document. If the workflows differ, preserve the document's visual conventions and choose a layout that matches the new relationships. Use these patterns as starting points.

   | Workflow | Diagram and layout | Color emphasis |
   | --- | --- | --- |
   | Linear process or delivery pipeline | Left-to-right flowchart on a wide page. Use top-to-bottom for a narrow page or long labels. Show parallel stages as branches that visibly rejoin when the workflow has a merge point. | Neutral steps with blue for milestones or teal for handoffs. |
   | Approval, branching, or escalation | Top-to-bottom flowchart with decision diamonds and explicit branch labels where supported. | Amber for decisions or pending review, green for approved outcomes, and red for rejection or failure. |
   | Architecture or data flow | Flowchart arranged from inputs through systems to outputs. Group related components by layer or ownership when the renderer supports it. | Muted blue for internal systems, slate for external dependencies, and teal for data stores when those distinctions matter. |
   | API calls or cross-service handoffs | Sequence diagram with participants ordered by their role in the interaction and messages read from top to bottom. | Muted participant colors to distinguish roles where supported. Reserve amber or red for alternate or error paths that readers need to notice. |
   | Cross-team workflow where ownership matters | Flowchart grouped by team or role where supported. Label handoffs and keep the path through groups easy to follow. | Use light group fills to distinguish owners and reserve status colors for decisions and outcomes. |
   | Lifecycle or status transitions | State diagram where supported. Use a flowchart with labeled states and transitions for TechDocForge's built-in PNG renderer. Make return paths and terminal states easy to find. | Slate for inactive states, blue for active states, and green or red for explicit success or failure. |
   | Incident response or recovery | Flowchart that follows detection, triage, response, and recovery. Label escalation paths and show retry loops only when the source describes them. | Amber for triage or escalation, red for failure, and green for confirmed recovery. |

3. Keep styling consistent across related diagrams. Use the reference or document palette when it makes the workflow clear. Otherwise, start with the light fills and dark outlines below and apply only the roles the diagram needs. Pair color with text labels, shape, or grouping so the diagram also works in grayscale. Use short labels, strong text contrast, enough spacing, and clear connections. Wrap long labels and reduce crossing edges.

   | Visual role | Fill | Outline |
   | --- | --- | --- |
   | Neutral step or external dependency | `#F1F5F9` | `#475569` |
   | Active state, primary system, or milestone | `#DBEAFE` | `#1D4ED8` |
   | Handoff or data store | `#CCFBF1` | `#0F766E` |
   | Decision, pending review, or escalation | `#FEF3C7` | `#92400E` |
   | Approval, completion, or recovery | `#DCFCE7` | `#166534` |
   | Failure or rejection | `#FEE2E2` | `#991B1B` |

   Use `#0F172A` for text on these fills. When using multiple owner colors, keep them distinct from the status colors used in the same diagram.
4. Check what the target renderer supports before choosing styling syntax. TechDocForge's built-in PNG renderer uses a fixed palette and does not apply Mermaid classes or themes. Where color styling is unavailable, communicate the same distinctions through labels and layout. If the task requires color in PNG output, verify that the selected rendering path actually applies it.
5. In sequence diagrams, keep message labels separate from arrows and lifelines; allocate row height for wrapped messages.
6. Render to PNG using the supported local renderer. Preserve the Mermaid source in the editable Markdown; apply preview-only rendering without altering the source.
7. Verify the actual rendered image, not just parsed Markdown. Check that labels are legible, nodes and edges do not overlap, the entire image is visible, and the diagram still makes sense at preview and document-export sizes.
8. Add or update tests for representative diagrams, including long labels, branches, multiple incoming/outgoing edges, and image materialization. Run focused preview/export tests and inspect a rendered sample.
