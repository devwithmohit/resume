# UI_UX.md — UI/UX Design Document

## 1. Current UI Structure

The application is a **single-page Streamlit app** with a wide layout. There is no routing, no multi-page navigation, and no modal dialogs. All interaction happens in a single scrollable view.

### Screen Inventory

| #   | Section                     | Streamlit Component                         | Location                        |
| --- | --------------------------- | ------------------------------------------- | ------------------------------- |
| 1   | **Sidebar — Navigation**    | `st.sidebar.header` + `st.sidebar.markdown` | Left panel (collapsible)        |
| 2   | **Sidebar — Credits**       | `st.sidebar.markdown` (HTML)                | Left panel (bottom)             |
| 3   | **Page Title + Tagline**    | `st.title` + `st.markdown`                  | Main area (top)                 |
| 4   | **Job Description Input**   | `st.text_area` (150px height)               | Main area                       |
| 5   | **Resume Upload**           | `st.file_uploader` (PDF only)               | Main area                       |
| 6   | **Upload Success Banner**   | `st.success`                                | Main area (conditional)         |
| 7   | **Insights Section Header** | `st.header` + `st.markdown`                 | Main area                       |
| 8   | **Action Buttons**          | `st.expander` → 7 × `st.button`             | Main area (collapsible)         |
| 9   | **AI Response Output**      | `st.subheader` + `st.write`                 | Main area (bottom, conditional) |
| 10  | **PDF Download Button**     | `st.download_button`                        | Main area (bottom, conditional) |

---

## 2. User Flows

### Primary Flow: Resume Analysis

```
┌──────────────┐     ┌──────────────┐     ┌─────────────────┐
│ Paste Job     │────▶│ Upload Resume │────▶│ Expand "Resume  │
│ Description   │     │ (PDF)        │     │ Analysis Options"│
└──────────────┘     └──────────────┘     └───────┬─────────┘
                                                   │
                                          ┌────────▼────────┐
                                          │ Click one of 5   │
                                          │ analysis buttons │
                                          └────────┬────────┘
                                                   │
                                          ┌────────▼────────┐
                                          │ View AI response │
                                          │ in main area     │
                                          └─────────────────┘
```

### Secondary Flow: PDF Generation

```
┌──────────────┐     ┌──────────────┐     ┌───────────────────┐
│ Paste Job     │────▶│ Upload Resume │────▶│ Click "Optimize   │
│ Description   │     │ (PDF)        │     │ Resume" or "Cover │
└──────────────┘     └──────────────┘     │ Letter"           │
                                          └────────┬──────────┘
                                                   │
                                          ┌────────▼────────┐
                                          │ Wait for AI +    │
                                          │ PDF generation    │
                                          └────────┬────────┘
                                                   │
                                          ┌────────▼────────┐
                                          │ Click download   │
                                          │ button           │
                                          └─────────────────┘
```

### Navigation Map

```
┌────────────────────────────────────────────────┐
│                SINGLE PAGE APP                  │
│                                                │
│  ┌─────────┐                                   │
│  │ Sidebar  │  ┌──────────────────────────────┐│
│  │ - Nav    │  │ Title                        ││
│  │   hints  │  │ JD Input                     ││
│  │ - Credit │  │ Resume Upload                ││
│  │          │  │ Analysis Options (Expander)  ││
│  │          │  │   └─ 7 Action Buttons        ││
│  │          │  │ AI Output Area               ││
│  │          │  │ Download Button (conditional) ││
│  └─────────┘  └──────────────────────────────┘│
└────────────────────────────────────────────────┘
```

---

## 3. Design Patterns & Component Library

### Framework

- **Streamlit** — All UI components are Streamlit built-ins. No custom HTML components, no JavaScript, no CSS framework beyond Streamlit's default dark theme.

### Components Used

| Streamlit Component    | Usage                                                   |
| ---------------------- | ------------------------------------------------------- |
| `st.title()`           | Page heading                                            |
| `st.header()`          | Section headings                                        |
| `st.subheader()`       | Response heading                                        |
| `st.markdown()`        | Descriptive text, HTML injection for styling            |
| `st.text_area()`       | Job description input (with placeholder + help tooltip) |
| `st.file_uploader()`   | PDF resume upload                                       |
| `st.expander()`        | Collapsible button group                                |
| `st.button()`          | 7 action triggers                                       |
| `st.success()`         | Upload confirmation                                     |
| `st.warning()`         | Missing resume alert                                    |
| `st.error()`           | PDF generation failure                                  |
| `st.write()`           | AI response rendering                                   |
| `st.download_button()` | PDF file download                                       |
| `st.sidebar`           | Navigation and credits                                  |

### Design Patterns

- **Imperative layout**: Components are rendered top-to-bottom in code order.
- **Callback-free**: Buttons use `if st.button()` checks rather than Streamlit callbacks.
- **No state management**: `st.session_state` is not used anywhere. Each interaction re-runs the full script.

---

## 4. UX Strengths

1. **Low friction entry**: Only two inputs required (JD + PDF) before users can access all features.
2. **Clear labeling**: Each button has a descriptive name that communicates its purpose.
3. **Immediate feedback**: Upload success is confirmed with a green banner.
4. **Collapsible actions**: The expander keeps the button list tidy and scannable.
5. **Sidebar guidance**: Navigation hints explain each section for first-time users.
6. **Download affordance**: Generated files are immediately downloadable, no extra navigation.

---

## 5. UX Friction Points

| #   | Issue                               | Severity | Details                                                                                                                                                                     |
| --- | ----------------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **No loading indicator**            | High     | Clicking an analysis button triggers an API call that can take 5–15 seconds. The user sees no spinner, progress bar, or status message during this time. It appears frozen. |
| 2   | **Response replaces on each click** | High     | Only one response is visible at a time. Clicking a new button overwrites the previous analysis with no way to compare or revisit.                                           |
| 3   | **No input validation on JD**       | Medium   | Users can click analysis buttons with an empty job description, and the AI will process the resume without JD context, producing garbage output.                            |
| 4   | **Button placement below fold**     | Medium   | On smaller screens, the expander with all action buttons may be below the visible area, requiring scrolling. The user may not realize they exist.                           |
| 5   | **File upload label hidden**        | Medium   | `label_visibility="collapsed"` on the file uploader makes it harder to identify the upload area, especially for screen readers.                                             |
| 6   | **No response formatting**          | Medium   | AI responses rendered via `st.write()` — markdown formatting depends entirely on what Gemini returns. Inconsistent structure across features.                               |
| 7   | **Generated PDFs use Courier font** | Low      | The Courier monospace font in generated PDFs looks low-quality and unprofessional compared to modern resume templates.                                                      |
| 8   | **No history or comparison**        | Low      | Users cannot see past analyses or compare results before and after optimization.                                                                                            |
| 9   | **Sidebar is informational only**   | Low      | The sidebar navigation text describes features but doesn't link to or scroll to anything. It's static help text, not actual navigation.                                     |

---

## 6. Accessibility Notes

| Area                      | Status     | Details                                                                                                                                                  |
| ------------------------- | ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Keyboard navigation**   | Partial    | Streamlit provides basic tab-order for buttons and inputs, but custom HTML in sidebar lacks ARIA attributes                                              |
| **Screen reader support** | Poor       | `label_visibility="collapsed"` on file uploader removes the accessible label; `unsafe_allow_html=True` blocks inject raw HTML without semantic structure |
| **Color contrast**        | Acceptable | Streamlit's dark theme generally passes WCAG AA for text contrast                                                                                        |
| **Focus indicators**      | Default    | Streamlit provides default browser focus rings; no custom enhancement                                                                                    |
| **Error messaging**       | Acceptable | `st.warning()` and `st.error()` are visually distinct; no ARIA live regions for dynamic updates                                                          |

---

## 7. Responsiveness Notes

| Area           | Status   | Details                                                                                               |
| -------------- | -------- | ----------------------------------------------------------------------------------------------------- |
| **Layout**     | Good     | `layout="wide"` uses full viewport width; Streamlit handles basic responsive reflow                   |
| **Mobile**     | Limited  | Streamlit sidebar collapses on mobile but button text may truncate; text areas are usable but cramped |
| **Tablet**     | Adequate | Wide layout works well on tablet-sized screens                                                        |
| **Typography** | Default  | Streamlit manages font scaling; no custom breakpoints or responsive typography                        |
