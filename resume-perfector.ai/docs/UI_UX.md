# UI_UX.md — UI/UX Design Document

🔄 Last updated: Documentation alignment for 6 roadmap features in docs/features.md

## 1. Current UI Structure

The application is a **single-page Streamlit app** with a wide layout. There is no routing, no multi-page navigation, and no modal dialogs. All interaction happens in a single scrollable view.

### Screen Inventory

| #   | Section                     | Streamlit Component                         | Location                 |
| --- | --------------------------- | ------------------------------------------- | ------------------------ |
| 1   | **Sidebar — Quick Guide**   | `st.sidebar.header` + `st.sidebar.markdown` | Left panel (collapsible) |
| 2   | **Sidebar — Credits**       | `st.sidebar.markdown` (HTML)                | Left panel (bottom)      |
| 3   | **Page Title + Tagline**    | `st.title` + `st.markdown`                  | Main area (top)          |
| 4   | **Input Section Header**    | `colored_header` (`streamlit-extras`)       | Main area                |
| 5   | **Job Description Input**   | `st.text_area` (150px height)               | Main area                |
| 6   | **Resume Upload**           | `st.file_uploader` (PDF or DOCX)            | Main area                |
| 7   | **Upload Success Banner**   | `st.success`                                | Main area (conditional)  |
| 8   | **Insights Section Header** | `colored_header` (`streamlit-extras`)       | Main area                |
| 9   | **Action Buttons Grid**     | `st.columns` + 7 × `st.button`              | Main area                |
| 10  | **Score Dashboard**         | `st.metric`, `st.progress`, `st.info`       | Main area (conditional)  |
| 11  | **Analysis History**        | `st.subheader`, `st.expander`, `st.write`   | Main area (conditional)  |
| 12  | **PDF Download Button**     | `st.download_button`                        | Main area (conditional)  |
| 13  | **Before/After Comparison** | `st.columns` + disabled `st.text_area`      | Main area (conditional)  |

---

## 2. User Flows

### Primary Flow: Resume Analysis

```
┌──────────────┐     ┌───────────────────┐     ┌────────────────┐
│ Paste Job     │────▶│ Upload Resume      │────▶│ Click analysis  │
│ Description   │     │ (PDF or DOCX)      │     │ button in grid  │
└──────────────┘     └───────────────────┘     └────────┬───────┘
                                                         │
                                                ┌────────▼────────┐
                                                │ Spinner + parse  │
                                                │ structured output│
                                                └────────┬────────┘
                                                         │
                                                ┌────────▼────────┐
                                                │ View dashboard,  │
                                                │ latest result,   │
                                                │ and history      │
                                                └─────────────────┘
```

### Secondary Flow: PDF Generation

```
┌──────────────┐     ┌───────────────────┐     ┌───────────────────┐
│ Paste Job     │────▶│ Upload Resume      │────▶│ Click "Generate   │
│ Description   │     │ (PDF or DOCX)      │     │ Optimized Resume" │
└──────────────┘     └───────────────────┘     └────────┬──────────┘
                                                         │
                                                ┌────────▼────────┐
                                                │ View before/after│
                                                │ comparison       │
                                                └────────┬────────┘
                                                         │
                                                ┌────────▼────────┐
                                                │ Download generated│
                                                │ PDF              │
                                                └─────────────────┘
```

### Navigation Map

```
┌────────────────────────────────────────────────┐
│                SINGLE PAGE APP                  │
│                                                │
│  ┌─────────┐                                   │
│  │ Sidebar  │  ┌──────────────────────────────┐│
│  │ - Quick  │  │ Title                        ││
│  │   guide  │  │ Colored Headers              ││
│  │ - Credit │  │ JD Input                     ││
│  │          │  │ Resume Upload (PDF/DOCX)     ││
│  │          │  │ Analysis Actions             ││
│  │          │  │   └─ 7 Action Buttons (Grid) ││
│  │          │  │ Score Dashboard              ││
│  │          │  │ AI Output + History          ││
│  │          │  │ Before/After Comparison      ││
│  │          │  │ Download Button (conditional) ││
│  └─────────┘  └──────────────────────────────┘│
└────────────────────────────────────────────────┘
```

---

## 3. Design Patterns & Component Library

### Framework

- **Streamlit** — All UI components are Streamlit built-ins. No custom HTML components, no JavaScript, no CSS framework beyond Streamlit's default dark theme.
- **streamlit-extras** — Used for colored section headers and metric card styling.

### Components Used

| Streamlit Component    | Usage                                                   |
| ---------------------- | ------------------------------------------------------- |
| `st.title()`           | Page heading                                            |
| `colored_header()`     | Styled section headings                                 |
| `st.subheader()`       | Response heading                                        |
| `st.markdown()`        | Descriptive text, HTML injection for styling            |
| `st.text_area()`       | Job description input (with placeholder + help tooltip) |
| `st.file_uploader()`   | PDF/DOCX resume upload                                  |
| `st.button()`          | 7 action triggers                                       |
| `st.columns()`         | Grid layout for actions and comparisons                 |
| `st.metric()`          | Overall ATS score display                               |
| `st.progress()`        | Category score bars                                     |
| `st.info()`            | Action item callouts                                    |
| `st.success()`         | Upload confirmation                                     |
| `st.warning()`         | Missing inputs and extraction warnings                  |
| `st.error()`           | PDF generation failure                                  |
| `st.write()`           | AI response rendering                                   |
| `st.download_button()` | PDF file download                                       |
| `st.sidebar`           | Navigation and credits                                  |

### Design Patterns

- **Imperative layout**: Components are rendered top-to-bottom in code order.
- **Callback-free**: Buttons use `if st.button()` checks rather than Streamlit callbacks.
- **Session-state driven**: `st.session_state` persists analysis history, score history, generated files, and before/after resume comparisons.

---

## 4. UX Strengths

1. **Low friction entry**: Only two inputs required (JD + PDF/DOCX) before users can access all features.
2. **Clear labeling**: Each button has a descriptive name that communicates its purpose.
3. **Immediate feedback**: Upload success and processing spinners make long operations visible.
4. **Scannable actions**: Button grid reduces friction compared to hidden expander controls.
5. **Dashboard visibility**: Structured score cards and category bars improve scanability.
6. **Comparison support**: Users can view previous analyses and before/after optimized resume content.
7. **Download affordance**: Generated files are immediately downloadable, no extra navigation.

---

## 5. UX Friction Points

| #   | Issue                                         | Severity | Details                                                                                                          |
| --- | --------------------------------------------- | -------- | ---------------------------------------------------------------------------------------------------------------- |
| 1   | **Score parsing depends on model compliance** | Medium   | Dashboard rendering for prompts 3-5 depends on valid JSON output. Non-compliant responses fall back to raw text. |
| 2   | **OCR environment dependency**                | Medium   | OCR fallback quality and availability depend on local OCR tooling and image conversion support.                  |
| 3   | **Long resume display in comparison view**    | Low      | Side-by-side text areas can become dense for very large resumes and may require significant scrolling.           |
| 4   | **Single-file download focus**                | Low      | The UI prioritizes the latest generated file for download; multi-file download management is still basic.        |

---

## 6. Accessibility Notes

| Area                      | Status     | Details                                                                                                              |
| ------------------------- | ---------- | -------------------------------------------------------------------------------------------------------------------- |
| **Keyboard navigation**   | Partial    | Streamlit provides basic tab-order for buttons and inputs, but custom HTML in sidebar lacks ARIA attributes          |
| **Screen reader support** | Improved   | File uploader label is visible; custom sidebar HTML credits still rely on raw HTML without additional ARIA semantics |
| **Color contrast**        | Acceptable | Streamlit's dark theme generally passes WCAG AA for text contrast                                                    |
| **Focus indicators**      | Default    | Streamlit provides default browser focus rings; no custom enhancement                                                |
| **Error messaging**       | Acceptable | `st.warning()` and `st.error()` are visually distinct; no ARIA live regions for dynamic updates                      |

---

## 7. Responsiveness Notes

| Area           | Status   | Details                                                                                                                           |
| -------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------- |
| **Layout**     | Good     | `layout="wide"` uses full viewport width; Streamlit handles basic responsive reflow                                               |
| **Mobile**     | Improved | Button grid is more discoverable than expander-based actions; comparison panels still require vertical scrolling on small screens |
| **Tablet**     | Adequate | Wide layout works well on tablet-sized screens                                                                                    |
| **Typography** | Default  | Streamlit manages font scaling; no custom breakpoints or responsive typography                                                    |

---

## 8. Planned UX Extensions (6 New Features)

### 8.1 Job Application Tracker

- New screen area: Application Tracker
- Primary interactions:
  - Add application form (company, role, status, dates)
  - Inline status updates
  - Follow-up reminder badges
- Visual pattern: simple multi-column status board (Saved, Applied, Interview, Offer, Rejected)

### 8.2 JD Keyword Gap Auto-Fixer

- New panel below analysis: Missing Keywords and Suggested Rewrites
- Interaction model:
  - Expandable suggestion cards
  - One-click apply into editable optimized draft
  - Regenerate PDF from accepted edits

### 8.3 ATS Score Trend Dashboard

- New dashboard screen for historical performance
- Visual components:
  - Trend chart (score over time)
  - Filter chips/selectors (company, role, date range)
  - Best version highlight card

### 8.4 Resume Versioning and Diff View

- New section: Resume Versions
- Interaction model:
  - Save snapshot with label
  - Select any two versions
  - View highlighted textual diff and restore

### 8.5 One-Click Tailored Application Pack

- New action button: Generate Application Pack
- Result area:
  - Progress states per artifact (resume, cover letter, prep notes)
  - Single ZIP download CTA

### 8.6 Basic User Accounts

- Entry flow:
  - Login/Signup gate (optional phase)
  - User profile panel
- UX impact:
  - Personalized history and persistent workspace
  - Data export and account delete options

### 8.7 UX Principles for These Additions

- Keep one primary CTA per section.
- Prefer progressive disclosure (expanders/cards) for dense AI output.
- Preserve current fast path for first-time users.
- Show explicit save state for all persisted actions.
