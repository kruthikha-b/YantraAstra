# YANTRAASTRA Frontend

> **"Predict. Explain. Act in Time."**  
> Professional Enterprise Web Interface for Time-Aware Adaptive Predictive Maintenance.

---

## 1. Overview & Architectural Design

The YANTRAASTRA frontend is an industrial-grade single-page application (SPA) built with **React 19**, **Vite**, **TypeScript**, and **Tailwind CSS**. It directly interfaces with the validated Flask backend (`/api/v1`) and ML inference engine developed across Phases A–G.

The design strictly matches the layout, density, and aesthetic of the official YANTRAASTRA UI reference:
1. **Landing Page (Launch):** High-impact technical hero, platform capabilities, pipeline flowchart, and fleet dashboard preview.
2. **Login Page:** Enterprise split authentication screen with security disclaimer and persistent JWT session handling.
3. **Dashboard (Dark & Light Mode):** High-density KPI cards, fleet risk trend line chart, machine risk distribution ring chart, urgent alerts ticker, highest-risk attention cards, and quick actions.
4. **Machines Fleet View:** Searchable, filterable, and paginated table with real-time risk badges, failure probabilities, asset creation, and bulk CSV ingestion.
5. **Machine Details (7 Tabs):**
   - **Overview:** Physical asset technical specifications, prediction summary, key sensor readings, and prominent recommended operational intervention banner.
   - **Telemetry:** Ingested sensor time-series observations and live simulation tools.
   - **Predictions:** History log of ML inference passes, calibrated probabilities, and horizons.
   - **SHAP Explanation:** TreeSHAP bidirectional horizontal bar chart visualizing local feature attributions with the mandatory statistical disclaimer.
   - **Maintenance:** Machine-specific work orders and dispatch actions.
   - **History / LSS:** Adaptive maintenance timeline ($LSS = Horizon - Duration - Buffer$) and audit revision log.
   - **Configuration:** Hierarchical maintenance parameters (maintenance duration, safety buffers, probability thresholds).
6. **Alerts & Notification Center:** Live alert lifecycle management (Active $\to$ Acknowledged $\to$ Resolved) and multi-channel notification audit log (in-app, email SMTP, SMS Twilio in development mode).
7. **Maintenance Center:** Lifecycle management of work orders (Scheduled, In Progress, Completed, Overdue).
8. **Operational Analytics:** Aggregated fleet health trends, risk distributions, and intervention throughput.
9. **Model Registry & Governance:** Live metadata, versioning, calibration status, and validation metrics from `/api/v1/models`.
10. **Organization, Plants & RBAC Users:** Multi-tenant facility management and role-based access control.
11. **Settings & Themes:** Instant Dark Mode / Light Mode toggle, profile information, and delivery provider diagnostic status.

---

## 2. Core ML Semantics & Scientific Integrity

- **Persistent Physical Asset vs Dataset ID:**
  - `machine_id` strictly identifies persistent physical machine assets (e.g. `MILL-001`, `CNC-042`).
  - `source_record_id` and `source_id_type` are reserved for dataset record identifiers (such as AI4I Product ID or UDI).
- **AI4I Non-Fabrication Rule:**
  - AI4I does not support genuine continuous RUL in hours. The UI strictly renders `"RUL: Not available"` and explanatory notices without fabricating hours or fake Latest Safe Start timestamps.
- **Genuine Horizon Support:**
  - Where the backend supplies continuous RUL (e.g. PRONOSTIA in hours, CNC in cycles), the UI displays the adaptive maintenance timeline and Latest Safe Start with genuine units.
- **SHAP Attribution Disclaimer:**
  - SHAP feature contributions are prominently labeled as statistical model attributions, explicitly stating that they represent model influence and must not be interpreted as causal physical root causes.

---

## 3. Theme System (Dark Mode & Light Mode)

The UI provides a unified theme system with deep dark mode (default) and clean high-contrast light mode:
- **Dark Mode:** Deep charcoal/navy background (`#070d1e`, `bg-slate-950`), navy cards (`#0b1329`, `bg-slate-900/60`), subtle borders (`border-slate-800`), cyan/blue accents, and glowing status indicators.
- **Light Mode:** High-contrast crisp white background, clean white cards, dark navy text, and accessible slate borders.
- Persistent across page reloads via `localStorage` and toggled from both the header and Settings.

---

## 4. Running the Application

### A. Start the Backend API Server
```bash
# From workspace root:
python3 -m backend.app
# Backend runs on http://0.0.0.0:5001 with API at http://localhost:5001/api/v1
```

### B. Start the Frontend in Development Mode
```bash
# In frontend directory:
cd frontend
npm run dev
# Vite runs on http://localhost:5173 with API requests proxied to :5001
```

### C. Build and Run Production Bundle
```bash
cd frontend
npm run build
# The build output is saved in frontend/dist/ and automatically served by Flask at http://localhost:5001/
```

### D. Default Authentication Credentials
Seed demo accounts created during initial backend setup:
- **Administrator:** `admin@yantraastra.ai` / `AdminPass123!`
- **Maintenance Engineer:** `engineer@yantraastra.ai` / `EngineerPass123!`
- **Plant Manager:** `manager@yantraastra.ai` / `ManagerPass123!`
