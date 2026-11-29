# UI/UX Design System & Interface Specification — DocuMind AI

**Document Version:** 1.0.0  
**Status:** Approved Specification  
**Design System:** Modern Enterprise Clean (Tailwind CSS 3.4+ / 4.x + Lucide Icons)  
**Target Viewports:** Responsive Web (Desktop 1440px primary, Laptop 1280px, Tablet 768px, Mobile 375px)  

---

## 1. UI/UX Principles & Design Philosophy

DocuMind AI's user interface is designed around four core tenets:
1. **Cognitive Clarity:** Dense business documents require an uncluttered, high-contrast, distraction-free reading and chatting canvas.
2. **Transparent Grounding:** AI outputs must never feel like a black box. Citations are first-class visual elements, styled as prominent clickable pills that link directly to source text.
3. **Optimistic & Informative States:** Asynchronous ingestion processes clearly communicate real-time progress (uploading -> parsing -> chunking -> embedding -> ready) rather than silent spinners.
4. **Accessible by Default:** Full keyboard navigation, strict WCAG 2.1 AA color contrast compliance, and semantic HTML landmarks.

---

## 2. Color Palette & Theming (Tailwind CSS)

DocuMind AI provides both Light and Dark themes, with dark mode as a preferred setting for deep analytical sessions.

### 2.1 Primary & Neutral Tokens

| Token Name | Light Mode (Hex / Class) | Dark Mode (Hex / Class) | Usage |
| :--- | :--- | :--- | :--- |
| **Primary Brand (Indigo)** | `#4F46E5` (`indigo-600`) | `#6366F1` (`indigo-500`) | Primary buttons, active indicators, brand logos |
| **Primary Hover** | `#4338CA` (`indigo-700`) | `#4F46E5` (`indigo-600`) | Interactive button hover states |
| **Canvas Background** | `#F8FAFC` (`slate-50`) | `#0F172A` (`slate-900`) | Main application page background |
| **Surface / Card Background** | `#FFFFFF` (`white`) | `#1E293B` (`slate-800`) | Sidebar panels, modal cards, chat bubbles |
| **Border / Divider** | `#E2E8F0` (`slate-200`) | `#334155` (`slate-700`) | Subtle structural borders |
| **Text Primary** | `#0F172A` (`slate-900`) | `#F8FAFC` (`slate-50`) | Headings, user chat messages, titles |
| **Text Secondary / Muted** | `#64748B` (`slate-500`) | `#94A3B8` (`slate-400`) | Metadata, timestamps, helper text |
| **Citation Accent (Emerald)** | `#059669` (`emerald-600`) | `#10B981` (`emerald-500`) | Verified source pills, highlight overlays |
| **Warning / Processing** | `#D97706` (`amber-600`) | `#F59E0B` (`amber-500`) | Ingestion progress, unindexed warnings |
| **Error / Destructive** | `#DC2626` (`red-600`) | `#EF4444` (`red-500`) | Ingestion errors, delete document modals |

---

## 3. Typography & Hierarchy

The interface uses standard system sans-serif fonts (`Inter`, system UI font stack) to ensure instant rendering without external font download latency.

| Scale Token | Font Size | Line Height | Font Weight | Usage Example |
| :--- | :--- | :--- | :--- | :--- |
| `text-2xl` | 24px (1.50rem) | 32px | Bold (700) | Main page titles, dashboard headings |
| `text-xl` | 20px (1.25rem) | 28px | Semibold (600) | Document titles, modal headers |
| `text-lg` | 18px (1.125rem) | 26px | Medium (500) | Conversation thread titles |
| `text-base` | 16px (1.00rem) | 24px | Regular (400) | Chat bubble content, document paragraphs |
| `text-sm` | 14px (0.875rem) | 20px | Regular / Med | Navigation items, table data, form labels |
| `text-xs` | 12px (0.75rem) | 16px | Medium (500) | Citation tags, status pills, timestamps |
| `font-mono` | 13px (0.812rem) | 20px | Regular (400) | Code blocks, chunk hashes, technical metadata |

---

## 4. Layout Architecture & Workspace Wireframes

The main application adopts a 3-column collapsible desktop layout:
1. **Left Column (260px):** Workspace selector, document library, and conversation history.
2. **Center Column (Fluid):** Primary conversational chat canvas and query bar.
3. **Right Column (380px, Slide-Over):** Citation inspector and document excerpt viewer.

### 4.1 Desktop Master Wireframe

```
+-------------------------------------------------------------------------------------------------------------+
| DocuMind AI  [Workspace: Legal & Compliance v]                       [Search Workspace]  [User: Sarah C. v] |
+-----------------+-----------------------------------------------------------+-------------------------------+
| SIDEBAR (260px) | CHAT CANVAS (Fluid Center)                                | CITATION DRAWER (380px)       |
|                 |                                                           |                               |
| + New Chat      |  [Conversation: Q3 Financial Audit Review]                | Source Document:              |
|                 |                                                           | Annual_Report_2024.pdf        |
| DOCUMENTS (12)  |  User:                                                    | Page: 18 | Chunk #42          |
| > Annual_Report |  "What was the total operating cash flow in 2024?"        | Similarity Score: 94.2%       |
| > MSA_Agreement |                                                           +-------------------------------+
| > Audit_Policy  |  Assistant:                                               | Highlighted Excerpt:          |
| + Upload Doc    |  "Net cash generated from operating activities totaled    | "...Net cash generated from   |
|                 |   $412.3 million for the fiscal year ended                | operating activities totaled  |
| CONVERSATIONS   |   December 31, 2024 [Doc: 1, Page: 18]."                  | $412.3 million for the fiscal |
| * Q3 Audit (act)|                                                           | year ended Dec 31, 2024,      |
| * Vendor SLA    |   +---------------------------------------+               | driven by operational margin  |
| * HR Compliance |   | [Pill] Doc: 1 (Annual_Report) Page 18 |               | expansion in cloud..."        |
|                 |   +---------------------------------------+               |                               |
|                 |                                                           | [Open Full PDF at Page 18 ->] |
| [Org Settings]  |  [Type your question about documents...       ] [Send >]  |                               |
+-----------------+-----------------------------------------------------------+-------------------------------+
```

---

## 5. Core Component Design Specifications

### 5.1 Document Upload Modal & Drag-and-Drop Zone
- **Visual Design:** Dashed border container (`border-dashed border-2 border-slate-300 dark:border-slate-600`), hover state highlights with indigo glow.
- **States:**
  1. *Idle:* Drag and drop area with "Browse files" button, displaying accepted types (`PDF, DOCX, TXT - Max 25MB`).
  2. *Uploading / Validating:* Animated progress bar with upload percentage.
  3. *Processing Steps Indicator:*
     - Step 1: File integrity & virus validation (`Checked`)
     - Step 2: Text extraction (`In Progress...`)
     - Step 3: Semantic chunking (`Pending`)
     - Step 4: Vector embedding & indexing (`Pending`)
  4. *Complete:* Green check badge with direct button to "Start Chatting".

### 5.2 Conversational Chat Bubbles
- **User Bubble:** Right-aligned, solid background (`bg-indigo-600 text-white rounded-2xl rounded-tr-sm px-4 py-3`).
- **Assistant Bubble:** Left-aligned, subtle neutral card (`bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-slate-100 rounded-2xl rounded-tl-sm px-5 py-4 shadow-sm`).
- **Markdown Rendering:** Supports code blocks with syntax highlighting, bullet lists, markdown tables, and bold highlights.
- **Streaming Cursor:** Pulsing blinking caret (`animate-pulse`) rendered inline while tokens stream from Ollama.

### 5.3 Interactive Citation Pill Component
- **Component Anatomy:**
  ```html
  <button class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200 hover:bg-emerald-100 dark:bg-emerald-950/40 dark:text-emerald-400 dark:border-emerald-800 transition-colors">
    <FileTextIcon class="w-3.5 h-3.5 text-emerald-600" />
    <span>Doc: Annual_Report.pdf</span>
    <span class="text-emerald-500 font-semibold">• p.18</span>
  </button>
  ```
- **Interaction:** On click, dispatches event to open the right-hand slide-over drawer, focusing and smoothly scrolling to the highlighted passage.

---

## 6. Responsive Breakpoint Rules

| Breakpoint | Window Width | Layout Behavior |
| :--- | :--- | :--- |
| **Desktop (`lg` / `xl`)** | >= 1024px | 3-column full view (Sidebar + Chat + Citation Drawer). |
| **Tablet (`md`)** | 768px – 1023px | Sidebar collapses to drawer icon; Citation drawer opens as overlay modal. |
| **Mobile (`sm`)** | < 768px | Single-column stack. Bottom navigation bar for switching between Docs, Chat, and Citations. |

---

## 7. Accessibility (WCAG 2.1 AA Compliance)

1. **Color Contrast:** All body text meets minimum 4.5:1 contrast ratio against card backgrounds. Large headings meet 3:1.
2. **Keyboard Traps:** Modals and slide-over drawers trap focus with the `Escape` key programmed to dismiss.
3. **Screen Reader Tags:** All interactive icon buttons (`Send`, `Upload`, `Delete`) include explicit `aria-label` attributes.
4. **Reduced Motion:** Respects `prefers-reduced-motion` media queries by disabling pulsing animations and instant-sliding drawers.
