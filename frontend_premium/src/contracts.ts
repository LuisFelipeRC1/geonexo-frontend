export type AnalysisMode = "complete" | "simulated_gap" | "natural_gap";
export type CopilotOrigin = "Groq" | "Gemini" | "Síntese local";
export type ReviewState = "pending" | "approved" | "open";

export interface Interval {
  from: number;
  to: number;
  unit?: string;
}

export interface IntegritySnapshot {
  total?: number;
  measured?: number;
  measured_count?: number;
  missing?: number;
  missing_count?: number;
  accepted?: number;
  accepted_count?: number;
  open?: number;
  open_count?: number;
  coverage_gap_percent?: number | null;
  coverage_percent?: number;
  reconstructed_coverage_percent?: number;
}

export interface ReferenceMetrics {
  mae?: number | null;
  rmse?: number | null;
  pixels?: number | null;
}

export interface ReviewCandidate {
  region_id: string | number;
  category?: string;
  label?: string;
  title?: string;
  priority?: string;
  message?: string;
  depth_from?: number;
  depth_to?: number;
  azimuth_from?: number;
  azimuth_to?: number;
  plot_position_pct?: number;
  score?: number;
  evidence?: string;
  limitations?: string[];
  review_state?: string;
  observation?: string;
}

export interface CopilotFinding {
  text: string;
  evidence_ids?: string[];
}

export interface CopilotAction {
  text: string;
  evidence_ids?: string[];
  region_id?: string | number | null;
}

export interface CopilotResponse {
  answer: string;
  summary?: string;
  findings?: Array<string | CopilotFinding>;
  recommended_actions?: CopilotAction[];
  evidence_ids?: string[];
  evidence_values?: Record<string, number | string | null>;
  focus_region?: string | number | null;
  limitations?: string[];
  origin: CopilotOrigin;
  fallback_reason?: string;
  diagnostics?: Record<string, unknown>;
}

export interface CopilotTurn {
  request_id: string;
  question: string;
  response?: CopilotResponse | null;
  error?: string | null;
}

export type AnalysisImageKey =
  | "original"
  | "incomplete"
  | "opencv"
  | "interpolation"
  | "model"
  | "raw"
  | "reviewed"
  | "uncertainty"
  | "open"
  | "deviation";

export interface CylinderPreview {
  figure: { data: unknown[]; layout: Record<string, unknown> };
  layer: "Textura acústica" | "Regiões reconstruídas" | "Incerteza do modelo";
  alerts: boolean;
}

export interface AnalysisSnapshot {
  analysis_id: string;
  well_id: string;
  well_name?: string;
  available_wells?: string[];
  source_file: string;
  available_files?: string[];
  available_intervals?: Interval[];
  interval?: Interval;
  analysis_mode?: AnalysisMode;
  preferred_screen?: "reconstruction" | "uncertainty" | "productivity";
  image_geometry?: { plot_top: number; plot_height: number; canvas_height: number };
  copilot_provider?: { provider: "Groq" | "Gemini" | "Síntese local"; model: string | null; external_allowed: boolean };
  model?: string | { version?: string; artifact_version?: string } | null;
  parameters?: Record<string, unknown>;
  integrity?: IntegritySnapshot;
  reference_available?: boolean;
  reference_metrics?: Record<string, ReferenceMetrics>;
  experimental_metrics?: Record<string, ReferenceMetrics | null>;
  reference?: unknown;
  candidates?: ReviewCandidate[];
  images?: Partial<Record<AnalysisImageKey, string>>;
  depth?: number[];
  original?: unknown;
  raw?: unknown;
  reconstruction?: unknown;
  measured_mask?: unknown;
  estimated_mask?: unknown;
  abstained_mask?: unknown;
  signal?: unknown;
  risk_db?: unknown;
  cylinder_preview?: CylinderPreview;
  risk_summary?: {
    mean_db?: number | null;
    max_db?: number | null;
    finite_count?: number | null;
  };
  reconstruction_class?: unknown;
  acquisition_suspect_mask?: unknown;
  high_risk_mask?: unknown;
  recommended_thresholds?: Record<string, number>;
  model_outputs?: Record<string, unknown>;
  review_policy?: string;
  review_policies?: Array<{ id: string; label: string }>;
  deterministic_insights?: string[];
  copilot?: CopilotResponse | null;
  copilot_history?: CopilotTurn[];
  copilot_pending?: boolean;
  limitations?: string[];
  source?: string;
  source_revision?: string | null;
  value_unit?: string;
  depth_unit?: string;
  row_start?: number;
  rows?: number;
  limits?: number[] | null;
  colorscale?: string;
  reconstruction_performed?: boolean;
  engine_revision?: string;
  runtime_versions?: Record<string, string>;
  scope?: string;
}

export type UIEventType =
  | "select_well"
  | "select_file"
  | "select_interval"
  | "run_analysis"
  | "change_policy"
  | "set_cylinder_view"
  | "select_region"
  | "save_note"
  | "review_region"
  | "ask_copilot"
  | "poll_copilot"
  | "include_copilot_in_report"
  | "import_csv"
  | "export_report";

export interface UIEvent {
  event_id: string;
  analysis_id: string | null;
  context_key: string;
  type: UIEventType;
  created_at: string;
  payload: Record<string, unknown>;
}

export type ComponentMode = "preview" | "streamlit";
