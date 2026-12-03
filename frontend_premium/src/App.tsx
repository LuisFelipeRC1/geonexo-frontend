import { useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import * as Select from "@radix-ui/react-select";
import {
  Activity,
  ArrowRight,
  ArrowUp,
  Check,
  ChevronDown,
  Clock3,
  FileCheck2,
  FileText,
  Focus,
  Info,
  Layers3,
  Maximize2,
  MessageSquareText,
  ScanLine,
  ShieldCheck,
  Upload,
  Workflow,
  X,
} from "lucide-react";
import { createUIEvent } from "./adapters";
import { CylinderView } from "./CylinderView";
import type {
  AnalysisMode,
  AnalysisImageKey,
  AnalysisSnapshot,
  ComponentMode,
  CopilotResponse,
  CopilotTurn,
  Interval,
  ReviewCandidate,
  ReviewState,
  UIEvent,
  UIEventType,
} from "./contracts";

type Screen = "reconstruction" | "uncertainty" | "productivity";
type PreviewCopilotState = "idle" | "processing" | "gemini" | "local" | "error" | "empty";

export interface AppProps {
  snapshot: AnalysisSnapshot | null;
  mode?: ComponentMode;
  wellOptions?: string[];
  filesByWell?: Record<string, string[]>;
  intervalsByFile?: Record<string, Interval[]>;
  processing?: boolean;
  error?: string | null;
  onEvent?: (event: UIEvent) => void;
}

interface SelectOption {
  value: string;
  label: string;
}

const CATEGORY_LABELS: Record<string, string> = {
  missing: "Dados ausentes · candidato à revisão",
  acquisition_suspect: "Aquisição · candidata à revisão",
  reconstruction_risk: "Reconstrução · candidata à revisão",
  local_deviation: "Desvio local · candidato à revisão",
};

function SelectField({
  label,
  value,
  options,
  onChange,
  disabled = false,
  className = "",
}: {
  label: string;
  value: string;
  options: SelectOption[];
  onChange: (value: string) => void;
  disabled?: boolean;
  className?: string;
}) {
  if (!options.length) {
    return (
      <button className={`select-trigger ${className}`} type="button" disabled aria-label={label}>
        Sem dados <ChevronDown aria-hidden="true" />
      </button>
    );
  }
  const activeValue = options.some((option) => option.value === value)
    ? value
    : options[0].value;
  return (
    <Select.Root value={activeValue} onValueChange={onChange} disabled={disabled}>
      <Select.Trigger className={`select-trigger ${className}`} aria-label={label}>
        <Select.Value />
        <Select.Icon>
          <ChevronDown aria-hidden="true" />
        </Select.Icon>
      </Select.Trigger>
      <Select.Portal>
        <Select.Content className="select-content" position="popper" sideOffset={4}>
          <Select.Viewport>
            {options.map((option) => (
              <Select.Item className="select-item" key={option.value} value={option.value}>
                <Select.ItemText>{option.label}</Select.ItemText>
              </Select.Item>
            ))}
          </Select.Viewport>
        </Select.Content>
      </Select.Portal>
    </Select.Root>
  );
}

function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <span className={`brand ${compact ? "brand-small" : ""}`}>
      <svg viewBox="0 0 32 34" aria-hidden="true">
        <path
          d="M16 2 29 9.5v15L16 32 3 24.5v-15Z"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.5"
        />
        <path
          d="m9 13 7-4 7 4-7 4Zm0 7 7 4 7-4M16 17v7"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.5"
        />
      </svg>
      {!compact && (
        <span>
          Geo<span className="brand-light">Nexo</span>
          <sup>®</sup>
        </span>
      )}
    </span>
  );
}

function formatNumber(value: number | null | undefined, digits = 3): string {
  return typeof value === "number" && Number.isFinite(value)
    ? value.toLocaleString("pt-BR", { maximumFractionDigits: digits })
    : "—";
}

function formatDepth(value: number | undefined, unit = "m"): string {
  return typeof value === "number" && Number.isFinite(value)
    ? `${value.toLocaleString("pt-BR", { maximumFractionDigits: 1 })} ${unit}`
    : "—";
}

function modelName(snapshot: AnalysisSnapshot | null): string {
  if (typeof snapshot?.model === "string" && snapshot.model.trim()) return snapshot.model;
  if (snapshot?.model && typeof snapshot.model === "object") {
    return snapshot.model.version ?? snapshot.model.artifact_version ?? "Modelo não informado";
  }
  return "Modelo não informado";
}

function getCandidateLabel(candidate: ReviewCandidate): string {
  if (candidate.title) return candidate.title;
  if (candidate.label && !/^R\d+$/i.test(candidate.label)) return candidate.label;
  return CATEGORY_LABELS[candidate.category ?? ""] ?? "Candidata à revisão";
}

function candidateDisplayId(candidate: ReviewCandidate): string {
  return candidate.label && /^R\d+$/i.test(candidate.label)
    ? candidate.label
    : typeof candidate.region_id === "number"
      ? String(candidate.region_id).padStart(2, "0")
      : String(candidate.region_id).slice(0, 6);
}

function candidateId(candidate: ReviewCandidate | undefined): string | null {
  return candidate ? String(candidate.region_id) : null;
}

function makeContextKey(
  well: string,
  file: string,
  interval: Interval | undefined,
  analysisId: string | undefined,
): string {
  return [well, file, interval?.from ?? "", interval?.to ?? "", analysisId ?? ""].join("|");
}

function eventFor(
  snapshot: AnalysisSnapshot | null,
  contextKey: string,
  type: UIEventType,
  payload: Record<string, unknown>,
  analysisId: string | null = snapshot?.analysis_id ?? null,
): UIEvent {
  return createUIEvent(snapshot, contextKey, type, payload, analysisId);
}

function Header({
  snapshot,
  well,
  file,
  interval,
  files,
  intervals,
  wells,
  onWell,
  onFile,
  onInterval,
  onImport,
  onReport,
  onRun,
}: {
  snapshot: AnalysisSnapshot | null;
  well: string;
  file: string;
  interval: Interval | undefined;
  files: string[];
  intervals: Interval[];
  wells: string[];
  onWell: (value: string) => void;
  onFile: (value: string) => void;
  onInterval: (value: Interval) => void;
  onImport: () => void;
  onReport: () => void;
  onRun: () => void;
}) {
  const fileOptions = files.map((value) => ({ value, label: value }));
  const intervalOptions = intervals.map((value) => ({
      value: `${value.from}:${value.to}:${value.unit ?? ""}`,
      label: `${formatDepth(value.from, value.unit)} – ${formatDepth(value.to, value.unit)}`,
    }));
  const intervalValue = interval
    ? `${interval.from}:${interval.to}:${interval.unit ?? ""}`
    : "";
  return (
    <header className="global-header">
        <a className="brand-link" href="#" onClick={(event) => event.preventDefault()}>
          <Brand />
        </a>
        <span className="header-divider" />
        <span className="product-label">WELL INTELLIGENCE</span>
        <div className="header-right">
          <label className="well-selector">
            <span className="field-mini">POÇO ATIVO</span>
            <SelectField
              label="Selecionar poço"
              value={well}
              options={wells.map((value) => ({ value, label: value }))}
              onChange={onWell}
            />
          </label>
          <label className="header-file">
            <span className="field-mini">ARQUIVO</span>
            <SelectField
              label="Selecionar arquivo"
              value={file}
              options={fileOptions}
              onChange={onFile}
              disabled={!fileOptions.length}
            />
          </label>
          <label className="header-interval">
            <span className="field-mini">INTERVALO</span>
            <SelectField
              label="Selecionar intervalo"
              value={intervalValue}
              options={intervalOptions}
              onChange={(value) => {
                const [from, to, unit] = value.split(":");
                onInterval({ from: Number(from), to: Number(to), unit: unit || undefined });
              }}
              disabled={intervalOptions.length < 2}
            />
          </label>
          <button className="button button-outline" onClick={onImport} type="button">
            <Upload aria-hidden="true" />
            Importar CSV
          </button>
          <button className="button button-primary" onClick={onReport} type="button">
            <FileText aria-hidden="true" />
            Relatório
          </button>
          {snapshot?.analysis_mode !== "complete" && (
            <button
              className="button button-quiet header-run"
              onClick={onRun}
              type="button"
              disabled={!well || !file}
              title="Executar novamente a análise local"
            >
              <Activity aria-hidden="true" />
              Analisar
            </button>
          )}
        </div>
    </header>
  );
}

function PageHeading({
  snapshot,
  well,
  title,
  subtitle,
  tag,
}: {
  snapshot: AnalysisSnapshot | null;
  well: string;
  title: string;
  subtitle: string;
  tag: string;
}) {
  const interval = snapshot?.interval;
  return (
    <>
      <div className="breadcrumb">
        Workspace <span>/</span> <strong>{well || "Sem poço selecionado"}</strong>
      </div>
      <div className="page-heading">
        <div>
          <div className="heading-title">
            <h1>{title}</h1>
            <span className="outline-tag">{tag}</span>
          </div>
          <p>{subtitle}</p>
        </div>
        {snapshot && (
          <div className="well-meta">
            <span className="status-dot" />
            <strong>{well}</strong>
            <span>
              {interval
                ? `${formatDepth(interval.from, interval.unit)} – ${formatDepth(interval.to, interval.unit)}`
                : "Intervalo não informado"}
            </span>
            <span className="meta-chip">{snapshot.source_file}</span>
          </div>
        )}
      </div>
    </>
  );
}

function EmptyState({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="empty-state" role="status">
      <Info aria-hidden="true" />
      <strong>{title}</strong>
      <p>{detail}</p>
    </div>
  );
}

function AcousticView({
  snapshot,
  imageKey,
  selectedId,
  onSelect,
  showMarkers = true,
  emptyTitle,
  emptyDetail,
}: {
  snapshot: AnalysisSnapshot | null;
  imageKey: AnalysisImageKey;
  selectedId: string | null;
  onSelect?: (regionId: string) => void;
  showMarkers?: boolean;
  emptyTitle?: string;
  emptyDetail?: string;
}) {
  const image = snapshot?.images?.[imageKey];
  const [expanded, setExpanded] = useState(false);
  const candidates = snapshot?.candidates ?? [];
  const interval = snapshot?.interval;
  const imageGeometry = snapshot?.image_geometry ?? { plot_top: 30, plot_height: 280, canvas_height: 360 };
  const imageTitle: Record<AnalysisImageKey, string> = {
    original: snapshot?.analysis_mode === "simulated_gap" ? "Original verdadeiro" : "Imagem medida",
    incomplete: "Entrada com lacunas",
    opencv: "Reconstrução OpenCV",
    interpolation: "Interpolação horizontal e vertical",
    model: "Reconstrução GeoNexo IA",
    raw: "Reconstrução bruta",
    reviewed: "Resultado após revisão",
    uncertainty: "Indicador de incerteza",
    open: "Regiões em aberto",
    deviation: "Mapa de desvios",
  };
  return (
    <div className="acoustic-view">
      <div className="acoustic-frame">
        <div className="depth-axis">
          <span>PROF. {interval?.unit ? `(${interval.unit})` : ""}</span>
          {interval && (
            <>
              <span>{formatNumber(interval.from, 1)}</span>
              <span>{formatNumber(interval.to, 1)}</span>
            </>
          )}
        </div>
        <div className="acoustic-image">
          <div className="azimuth-axis" aria-label="Índice da amostra ao redor do poço">
            {snapshot?.candidates?.some((candidate) => candidate.azimuth_from !== undefined) && (
              <>
                <span>0</span>
                <span>45</span>
                <span>90</span>
                <span>135</span>
                <span>179</span>
              </>
            )}
          </div>
          {image ? (
            <>
              <img src={image} alt={`Imagem acústica fornecida pelo Python: ${imageKey}`} />
              <Dialog.Root open={expanded} onOpenChange={setExpanded}>
                <Dialog.Trigger asChild>
                  <button
                    className="image-expand-button"
                    type="button"
                    aria-label={`Ampliar imagem · ${imageTitle[imageKey]}`}
                  >
                    <Maximize2 aria-hidden="true" />
                  </button>
                </Dialog.Trigger>
                <Dialog.Portal>
                  <Dialog.Overlay className="dialog-overlay" />
                  <Dialog.Content className="image-dialog-content">
                    <div className="image-dialog-heading">
                      <div>
                        <Dialog.Title>{imageTitle[imageKey]}</Dialog.Title>
                        <Dialog.Description>
                          Visualização ampliada sem alterar a proporção da imagem.
                        </Dialog.Description>
                      </div>
                      <Dialog.Close asChild>
                        <button className="button button-quiet" aria-label="Fechar imagem ampliada" type="button">
                          <X aria-hidden="true" />
                        </button>
                      </Dialog.Close>
                    </div>
                    <img
                      className="image-dialog-image"
                      src={image}
                      alt={`Imagem ampliada: ${imageTitle[imageKey]}`}
                    />
                  </Dialog.Content>
                </Dialog.Portal>
              </Dialog.Root>
            </>
          ) : (
            <div className="acoustic-placeholder">
              <Layers3 aria-hidden="true" />
              <strong>
                {emptyTitle ??
                  (imageKey === "deviation" ? "Mapa de desvios não fornecido" : "Imagem acústica não fornecida")}
              </strong>
              <span>{emptyDetail ?? "A visualização será preenchida pelo snapshot Python."}</span>
            </div>
          )}
          {showMarkers &&
            onSelect &&
            candidates.map((candidate) =>
              typeof candidate.plot_position_pct === "number" ? (
                <button
                  className={`region-marker region-${candidate.region_id} ${
                    candidateId(candidate) === selectedId ? "selected" : ""
                  }`}
                  key={String(candidate.region_id)}
                  style={{ top: `calc(20px + (100% - 20px) * ${(imageGeometry.plot_top + imageGeometry.plot_height * candidate.plot_position_pct / 100) / imageGeometry.canvas_height})` }}
                  aria-label={`Selecionar região ${candidateDisplayId(candidate)}`}
                  onClick={() => onSelect(String(candidate.region_id))}
                  type="button"
                >
                  <span>{candidateDisplayId(candidate)}</span>
                </button>
              ) : null,
            )}
        </div>
      </div>
    </div>
  );
}

function ScreenNav({
  screen,
  onChange,
}: {
  screen: Screen;
  onChange: (value: Screen) => void;
}) {
  return (
    <nav className="screen-nav" aria-label="Telas principais">
      <button
        className={screen === "reconstruction" ? "active" : ""}
        onClick={() => onChange("reconstruction")}
        type="button"
      >
        <Layers3 aria-hidden="true" />
        Reconstrução
      </button>
      <button
        className={screen === "uncertainty" ? "active" : ""}
        onClick={() => onChange("uncertainty")}
        type="button"
      >
        <ShieldCheck aria-hidden="true" />
        Incerteza
      </button>
      <button
        className={screen === "productivity" ? "active" : ""}
        onClick={() => onChange("productivity")}
        type="button"
      >
        <Workflow aria-hidden="true" />
        Produtividade
      </button>
    </nav>
  );
}

function MetricsSummary({
  snapshot,
  mode,
  demo,
}: {
  snapshot: AnalysisSnapshot | null;
  mode: AnalysisMode;
  demo: boolean;
}) {
  const integrity = snapshot?.integrity;
  const measured = integrity?.measured ?? integrity?.measured_count;
  const accepted = integrity?.accepted ?? integrity?.accepted_count;
  const open = integrity?.open ?? integrity?.open_count;
  const missing = integrity?.missing ?? integrity?.missing_count;
  const noNaturalGap = mode === "natural_gap" && missing === 0;
  const reconstructionPending =
    snapshot?.reconstruction_performed === false && mode !== "complete" && !noNaturalGap;
  const coverage = integrity?.coverage_percent;
  const reconstructed =
    integrity?.reconstructed_coverage_percent ?? integrity?.coverage_gap_percent;
  const referenceAvailable =
    snapshot?.reference_available ??
    Boolean(snapshot?.reference !== undefined && snapshot.reference !== null);
  const experimental = mode === "simulated_gap" && referenceAvailable;
  const methodMetrics = snapshot?.reference_metrics ?? snapshot?.experimental_metrics ?? {};
  const modelMetrics = methodMetrics.model;
  const baselineMetrics = methodMetrics.opencv ?? methodMetrics.baseline;
  return (
    <div className="science-summary">
      <div>
        <span>Cobertura da entrada</span>
        <strong>
          {typeof coverage === "number"
            ? `${formatNumber(coverage, 1)}%`
            : typeof measured === "number"
              ? `${formatNumber(measured, 0)} medições`
              : "—"}
        </strong>
      </div>
      <div>
        <span>Estimativas mantidas</span>
        <strong>
          {reconstructionPending
            ? "—"
            : typeof reconstructed === "number"
            ? `${formatNumber(reconstructed, 1)}%`
            : typeof accepted === "number"
              ? formatNumber(accepted, 0)
              : "—"}
        </strong>
      </div>
      <div>
        <span>{experimental ? "MAE · modelo ativo" : "Regiões em aberto"}</span>
        <strong>
          {experimental
            ? formatNumber(modelMetrics?.mae)
            : reconstructionPending
              ? "—"
              : formatNumber(open, 0)}
        </strong>
      </div>
      <div>
        <span>RMSE · modelo ativo</span>
        <strong>{experimental ? formatNumber(modelMetrics?.rmse) : "N/D"}</strong>
      </div>
      {demo && experimental && baselineMetrics?.mae !== undefined && modelMetrics?.mae !== undefined && (
        <span className="fixture-data-note">Valores da fixture demonstrativa</span>
      )}
    </div>
  );
}

function ScientificScreen({
  snapshot,
  well,
  uncertainty,
  mode,
  onEvent,
  contextKey,
  demo,
  processing,
  error,
}: {
  snapshot: AnalysisSnapshot | null;
  well: string;
  uncertainty: boolean;
  mode: AnalysisMode;
  onEvent: (type: UIEventType, payload: Record<string, unknown>) => void;
  contextKey: string;
  demo: boolean;
  processing: boolean;
  error: string | null;
}) {
  const [previewPolicy, setPreviewPolicy] = useState<string | null>(null);
  useEffect(() => setPreviewPolicy(null), [contextKey]);
  const hasReference =
    snapshot?.reference_available ??
    Boolean(snapshot?.reference !== undefined && snapshot.reference !== null);
  const referenceAvailable = mode === "simulated_gap" && hasReference;
  const missingCount = snapshot?.integrity?.missing ?? snapshot?.integrity?.missing_count;
  const noNaturalGap = mode === "natural_gap" && missingCount === 0;
  const pendingReconstruction =
    mode !== "complete" && snapshot?.reconstruction_performed === false && !noNaturalGap;
  const metricSource = snapshot?.reference_metrics ?? snapshot?.experimental_metrics ?? {};
  const modelMetrics = metricSource.model;
  const opencvMetrics = metricSource.opencv ?? metricSource.baseline;
  const modeOptions: SelectOption[] = [
    { value: "complete", label: "Imagem completa" },
    { value: "simulated_gap", label: "Lacuna simulada" },
    { value: "natural_gap", label: "Lacuna natural" },
  ];
  const cards: { title: string; image: AnalysisImageKey; state: string }[] = uncertainty
    ? [
        { title: "Reconstrução bruta", image: "raw", state: "Estimativa do modelo" },
        { title: "Resultado após revisão", image: "reviewed", state: "Política aplicada" },
        { title: "Indicador de incerteza", image: "uncertainty", state: "Modelo ativo" },
        { title: "Regiões em aberto", image: "open", state: "Sem estimativa mantida" },
      ]
    : [
        {
          title: referenceAvailable ? "Original verdadeiro" : "Imagem medida",
          image: "original",
          state: referenceAvailable ? "Referência" : "Medições",
        },
        { title: "Entrada com lacunas", image: "incomplete", state: "Dados de entrada" },
        { title: "Reconstrução OpenCV", image: "opencv", state: "Baseline" },
        { title: "Reconstrução GeoNexo IA", image: "model", state: "Estimativa" },
      ];
  const visibleCards = cards;
  const unavailableTitle = noNaturalGap
    ? "Sem lacunas naturais"
    : pendingReconstruction
      ? "Aguardando reconstrução"
      : mode === "complete"
        ? "Reconstrução não necessária"
        : "Visualização não fornecida";
  const unavailableDetail = noNaturalGap
    ? "O backend confirmou que este intervalo não contém posições ausentes."
    : pendingReconstruction
      ? "Execute a reconstrução para receber esta imagem do backend."
      : mode === "complete"
        ? "Este intervalo está completo; nenhuma estimativa foi gerada."
        : "O backend não enviou esta visualização para o intervalo ativo.";
  const policyOptions = snapshot?.review_policies?.map((policy) => ({
    value: policy.id,
    label: policy.label,
  })) ?? [];
  const canPreview3d = !uncertainty && !demo && Boolean(snapshot?.source_revision) &&
    Boolean(snapshot?.reconstruction_performed) && Boolean(snapshot?.risk_db) &&
    mode !== "complete" && !pendingReconstruction;
  const cylinderPreview = canPreview3d ? snapshot?.cylinder_preview : undefined;

  return (
    <div className="page-container">
      <PageHeading
        snapshot={snapshot}
        well={well}
        title={
          uncertainty
            ? "Incerteza e qualidade da reconstrução"
            : "Reconstrução de imagens acústicas"
        }
        subtitle={
          uncertainty
            ? "Evidências para uma revisão cientificamente responsável."
            : "Compare a entrada, a reconstrução e a projeção espacial do intervalo."
        }
        tag={uncertainty ? "INCERTEZA" : "RECONSTRUÇÃO"}
      />
      {snapshot ? (
        <>
          <MetricsSummary snapshot={snapshot} mode={mode} demo={demo} />
          {mode === "complete" && (
            <div className="scientific-caveat">
              <Info aria-hidden="true" />
              <p>Imagem completa neste intervalo. Não há reconstrução nem indicador de incerteza para avaliar; investigue as regiões candidatas na estação de revisão.</p>
            </div>
          )}
          {noNaturalGap && (
            <div className="scientific-caveat">
              <Info aria-hidden="true" />
              <p>Este intervalo não contém lacunas naturais; a reconstrução não é necessária.</p>
            </div>
          )}
          {pendingReconstruction && (
            <div className="scientific-caveat">
              <Info aria-hidden="true" />
              <p>Há dados ausentes ou uma simulação selecionada. Execute a reconstrução para comparar as estimativas e identificar posições mantidas em aberto.</p>
              <button type="button" className="button button-primary" onClick={() => onEvent("run_analysis", {})}>
                Executar reconstrução
              </button>
            </div>
          )}
          <div className="science-controls">
            <span>
              <ScanLine aria-hidden="true" />
              Visualização sincronizada
            </span>
            <div>
              {canPreview3d && (
                <div className="view-mode-switch" role="group" aria-label="Visualização da reconstrução">
                  <button type="button" className={cylinderPreview ? "" : "view-mode-active"} aria-pressed={!cylinderPreview} aria-label="Visão 2D" onClick={() => onEvent("set_cylinder_view", { view: "2d" })}>
                    <ScanLine aria-hidden="true" /> Visão 2D
                  </button>
                  <button type="button" className={cylinderPreview ? "view-mode-active" : ""} aria-pressed={Boolean(cylinderPreview)} aria-label="Visão 3D" onClick={() => onEvent("set_cylinder_view", { view: "3d" })}>
                    <Layers3 aria-hidden="true" /> Visão 3D
                  </button>
                </div>
              )}
              {(
                <label className="control-label">
                  Tipo de análise
                  <SelectField
                    label="Tipo de análise"
                    value={mode}
                    options={modeOptions}
                    onChange={(value) =>
                      onEvent("run_analysis", { analysis_mode: value, context_key: contextKey })
                    }
                  />
                </label>
              )}
              {uncertainty && !pendingReconstruction && mode !== "complete" && policyOptions.length > 0 && (
                <label className="control-label">
                  Política de revisão
                  <SelectField
                    label="Política de revisão"
                    value={
                      (demo ? previewPolicy : null) ??
                      snapshot.review_policy ??
                      policyOptions[0].value
                    }
                    options={policyOptions}
                    onChange={(value) => {
                      if (demo) setPreviewPolicy(value);
                      onEvent("change_policy", { policy_id: value });
                    }}
                  />
                </label>
              )}
            </div>
          </div>
          {cylinderPreview ? (
            <section className="cylinder-panel" aria-label="Prévia cilíndrica 3D">
              <div className="cylinder-panel-header">
                <div>
                  <span className="cylinder-eyebrow">VISUALIZAÇÃO ESPACIAL · GEOMETRIA ESQUEMÁTICA</span>
                  <h2>Prévia cilíndrica 3D</h2>
                  <p>A mesma análise acústica em uma superfície que pode ser girada e aproximada.</p>
                </div>
                <button type="button" className="button button-outline" onClick={() => onEvent("set_cylinder_view", { view: "2d" })}>
                  <ScanLine aria-hidden="true" /> Voltar à visão 2D
                </button>
              </div>
              <div className="cylinder-panel-controls">
                <fieldset className="cylinder-layers">
                  <legend>Camada exibida</legend>
                  {(["Textura acústica", "Regiões reconstruídas", "Incerteza do modelo"] as const).map((layer) => (
                    <label key={layer} className={cylinderPreview.layer === layer ? "selected" : ""}>
                      <input type="radio" name="cylinder-layer" checked={cylinderPreview.layer === layer}
                        onChange={() => onEvent("set_cylinder_view", { view: "3d", layer, alerts: cylinderPreview.alerts })} />
                      {layer}
                    </label>
                  ))}
                </fieldset>
                <label className="cylinder-alert-toggle">
                  <input type="checkbox" checked={cylinderPreview.alerts}
                    onChange={(event) => onEvent("set_cylinder_view", { view: "3d", layer: cylinderPreview.layer, alerts: event.target.checked })} />
                  Mostrar alertas numerados
                </label>
              </div>
              <CylinderView preview={cylinderPreview} />
              <div className="cylinder-reading" id="cylinder-reading">
                <strong>Como ler esta projeção</strong>
                <p>{cylinderPreview.layer === "Regiões reconstruídas"
                  ? "Azul: estimativas aceitas. Amarelo: posições mantidas em aberto. As medições originais permanecem preservadas."
                  : cylinderPreview.layer === "Incerteza do modelo"
                    ? "As cores nas lacunas representam risk_db, erro absoluto esperado em dB. Esse valor não é uma probabilidade."
                    : "A textura mostra as medições originais e somente as estimativas aceitas. Lacunas em aberto continuam sem valor."}
                </p>
                <p>Raio normalizado = 1. A altura representa linhas do recorte e a volta representa índices de amostra. Não são dimensões físicas, ângulos medidos, orientação ou estruturas geológicas. Alertas são candidatos à revisão.</p>
              </div>
            </section>
          ) : <div className="science-grid">
            {visibleCards.map((card, index) => {
              const isModelCard = card.image === "model";
              const isBaselineCard = card.image === "opencv";
              const isInterpolationCard = card.image === "interpolation";
              const methodMetrics = isModelCard
                ? modelMetrics
                : isBaselineCard
                  ? opencvMetrics
                  : isInterpolationCard
                    ? metricSource.interpolation
                    : undefined;
              const canShowErrors = !uncertainty && referenceAvailable && Boolean(methodMetrics);
              const hasRisk = uncertainty && Boolean(snapshot.risk_summary);
              return (
                <section
                  className={`scientific-panel ${index === visibleCards.length - 1 ? "featured" : ""}`}
                  key={card.title}
                >
                  <div className="scientific-heading">
                    <span className="scientific-index">{String(index + 1).padStart(2, "0")}</span>
                    <span className="outline-tag">{card.state}</span>
                    <h2>{card.title}</h2>
                    <p>{mode === "complete" ? "Imagem completa · sem reconstrução" : "Dados fornecidos pela análise ativa"}</p>
                  </div>
                      {uncertainty &&
                      card.image === "open" &&
                      (snapshot.integrity?.open_count ?? snapshot.integrity?.open) === 0 ? (
                        <EmptyState title="Sem regiões em aberto" detail="A análise não informa regiões em aberto." />
                      ) : uncertainty && card.image === "open" ? (
                        <EmptyState title="Regiões em aberto não informadas" detail="O snapshot não inclui uma contagem ou máscara de regiões em aberto." />
                  ) : uncertainty && card.image === "uncertainty" && hasRisk ? (
                    <>
                      <AcousticView
                        snapshot={snapshot}
                        imageKey="uncertainty"
                        selectedId={null}
                        showMarkers={false}
                      />
                      <div className="risk-summary">
                        <strong>Erro absoluto esperado (dB)</strong>
                        <span>Média: {formatNumber(snapshot.risk_summary?.mean_db)} dB</span>
                        <span>Máximo: {formatNumber(snapshot.risk_summary?.max_db)} dB</span>
                        <small>Indicador de risco do modelo v2; não é probabilidade.</small>
                      </div>
                    </>
                  ) : uncertainty && card.image === "uncertainty" && snapshot.signal ? (
                    <>
                      <AcousticView
                        snapshot={snapshot}
                        imageKey="uncertainty"
                        selectedId={null}
                        showMarkers={false}
                      />
                      <div className="risk-summary">
                        <strong>Indicador de incerteza do modelo ativo</strong>
                        <span>Mapa fornecido pelo Python</span>
                        <small>Não representa percentual de confiança.</small>
                      </div>
                    </>
                  ) : (
                    <AcousticView
                  snapshot={snapshot}
                  imageKey={card.image}
                  selectedId={null}
                  showMarkers={false}
                  emptyTitle={unavailableTitle}
                  emptyDetail={unavailableDetail}
                    />
                  )}
                  <div className="image-metrics">
                    {canShowErrors ? (
                      <>
                        <span>
                          MAE<strong>{formatNumber(methodMetrics?.mae)}</strong>
                        </span>
                        <span>
                          RMSE<strong>{formatNumber(methodMetrics?.rmse)}</strong>
                        </span>
                      </>
                    ) : (
                      <span>
                        Métricas de erro<strong>N/D</strong>
                      </span>
                    )}
                    <span className="image-state">
                      <span className="status-dot" />
                      {hasRisk ? "risk_db" : card.state}
                    </span>
                  </div>
                </section>
              );
            })}
          </div>}
          {canPreview3d && !cylinderPreview && (
            <div className="cylinder-invitation">
              <div className="cylinder-invitation-icon"><Layers3 aria-hidden="true" /></div>
              <div>
                <strong>Prévia cilíndrica 3D</strong>
                <p>A mesma análise em uma projeção esquemática: medições, estimativas aceitas, regiões em aberto e alertas numerados. Selecione “Visão 3D” para explorar nesta tela.</p>
              </div>
              <span>Raio normalizado · sem dimensões físicas</span>
            </div>
          )}
          {!referenceAvailable && mode !== "complete" && !pendingReconstruction && !noNaturalGap && (
            <div className="scientific-caveat">
              <Info aria-hidden="true" />
              <p>
                <strong>Sem referência verdadeira.</strong> MAE e RMSE não são apresentados.
                Cobertura, divergência e risco não substituem métricas de erro observadas.
              </p>
            </div>
          )}
          {snapshot.limitations?.length ? (
            <div className="scientific-caveat">
              <Info aria-hidden="true" />
              <p>{snapshot.limitations.join(" ")}</p>
            </div>
          ) : null}
        </>
      ) : (
        <EmptyState
          title={processing ? "Análise em processamento" : error ? "Falha ao carregar análise" : "Aguardando análise"}
          detail={
            processing
              ? "Os resultados científicos continuam sob responsabilidade do Python."
              : error
                ? "A solicitação não foi concluída. Consulte os detalhes seguros do diagnóstico."
                : "Selecione um poço, arquivo e intervalo para receber os resultados científicos do Python."
          }
        />
      )}
    </div>
  );
}

function EvidenceValues({ response }: { response: CopilotResponse }) {
  const values = Object.entries(response.evidence_values ?? {});
  return values.length ? (
    <div className="evidence-values" aria-label="Evidências numéricas">
      {values.map(([id, value]) => (
        <span className="evidence-value" key={id}>
          <small>{id}</small>
          <strong>{typeof value === "number" ? formatNumber(value) : value ?? "—"}</strong>
        </span>
      ))}
    </div>
  ) : null;
}

function safeDiagnostics(response: CopilotResponse): string[] {
  const allowed = new Set(["failure_category", "attempts", "elapsed_ms", "http_status", "finish_reason"]);
  return Object.entries(response.diagnostics ?? {})
    .filter(([key, value]) => allowed.has(key) && ["string", "number", "boolean"].includes(typeof value))
    .map(([key, value]) => `${key}: ${String(value)}`);
}

function CopilotPanel({
  snapshot,
  well,
  contextKey,
  selected,
  candidates,
  onSelect,
  onEvent,
  processing,
  error,
  demo,
}: {
  snapshot: AnalysisSnapshot | null;
  well: string;
  contextKey: string;
  selected: string | null;
  candidates: ReviewCandidate[];
  onSelect: (id: string) => void;
  onEvent: (type: UIEventType, payload: Record<string, unknown>) => void;
  processing: boolean;
  error: string | null;
  demo: boolean;
}) {
  const [question, setQuestion] = useState("");
  const [previewMessages, setPreviewMessages] = useState<string[]>([]);
  const [pendingQuestion, setPendingQuestion] = useState<{ text: string; requestId: string; selectedRegion: string | null } | null>(null);
  const [previewState, setPreviewState] = useState<PreviewCopilotState>("idle");
  const history = snapshot?.copilot_history ?? [];
  const latest = history.at(-1)?.response ?? snapshot?.copilot ?? null;
  const busy = processing || Boolean(snapshot?.copilot_pending) || Boolean(pendingQuestion);
  const conversationRef = useRef<HTMLDivElement>(null);
  const scrollKey = `${history.length}|${history.at(-1)?.response?.answer ?? ""}|${pendingQuestion?.text ?? ""}|${previewMessages.length}`;
  useEffect(() => {
    if (conversationRef.current && (history.length || pendingQuestion || previewMessages.length)) {
      conversationRef.current.scrollTop = conversationRef.current.scrollHeight;
    }
  }, [scrollKey]);
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;
  useEffect(() => {
    if ((!snapshot?.copilot_pending && !pendingQuestion) || demo) return;
    const timer = window.setInterval(() => onEventRef.current("poll_copilot", pendingQuestion
      ? { request_id: pendingQuestion.requestId, question: pendingQuestion.text, selected_region_id: pendingQuestion.selectedRegion }
      : {}), 5000);
    return () => window.clearInterval(timer);
  }, [snapshot?.copilot_pending, pendingQuestion, contextKey, demo]);
  useEffect(() => {
    if (pendingQuestion && history.some((turn) => turn.request_id === pendingQuestion.requestId)) setPendingQuestion(null);
  }, [history, pendingQuestion]);
  const turns: CopilotTurn[] = history.length
    ? history
    : demo
      ? previewMessages.map((message, index) => ({ request_id: `preview-${index}`, question: message }))
      : latest
        ? [{ request_id: "legacy", question: "", response: latest }]
        : [];
  const optimistic = pendingQuestion && !history.some((turn) => turn.request_id === pendingQuestion.requestId)
    ? pendingQuestion.text : null;
  const previewStates: SelectOption[] = [
    { value: "idle", label: "Aguardando pergunta" },
    { value: "processing", label: "Gemini processando · simulação" },
    { value: "gemini", label: "Resposta Gemini · simulação" },
    { value: "local", label: "Síntese local · simulação" },
    { value: "error", label: "Erro · simulação" },
    { value: "empty", label: "Sem resposta · simulação" },
  ];
  const stateLabel = busy
    ? "Respondendo..."
    : latest
      ? "Pronto"
      : error
        ? "Erro"
        : demo
          ? {
              idle: "Prévia",
              processing: "Processando · simulação",
              gemini: "Resposta · simulação",
              local: "Resposta local · simulação",
              error: "Erro · estado demonstrativo",
              empty: "Resposta vazia · estado demonstrativo",
            }[previewState]
          : turns.length
            ? "Pronto"
            : snapshot ? "Pronto para pergunta" : "Aguardando análise";
  const visibleRegion = candidates.find((candidate) => String(candidate.region_id) === selected);

  useEffect(() => {
    setPreviewMessages([]);
    setPendingQuestion(null);
    setQuestion("");
    setPreviewState("idle");
  }, [contextKey]);

  const send = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const text = question.trim();
    if (!text || !snapshot || busy) return;
    if (demo) setPreviewMessages((current) => [...current, text]);
    const requestId = globalThis.crypto?.randomUUID?.() ?? `copilot-${Date.now()}`;
    if (!demo) setPendingQuestion({ text, requestId, selectedRegion: selected });
    onEvent("ask_copilot", { question: text, selected_region_id: selected, request_id: requestId });
    setQuestion("");
  };

  return (
    <aside className="copilot-panel">
      <div className="copilot-heading">
        <div className="copilot-mark">
          <Brand compact />
        </div>
        <div>
          <h2>GeoNexo Copilot</h2>
          <span>
            <span className="status-dot" />
            Contexto: {well || "sem análise"}
          </span>
        </div>
        <span className="demo-tag">{demo ? "PRÉVIA" : stateLabel}</span>
      </div>
      <div className="copilot-context">
        <MessageSquareText aria-hidden="true" />
        <span>
          Conectado à região{" "}
          <strong>{visibleRegion ? candidateDisplayId(visibleRegion) : "—"}</strong>
        </span>
        <span className="context-count">{candidates.length || 0} regiões</span>
      </div>
      {snapshot && (
        <div className="copilot-identity">
          <span><strong>Motor científico:</strong> {modelName(snapshot)} · CPU</span>
          <span>
            <strong>IA de texto:</strong> {snapshot.copilot_provider?.provider ?? (demo ? "prévia" : "não informada")}
            {snapshot.copilot_provider?.model ? ` · ${snapshot.copilot_provider.model}` : ""}
          </span>
          {!snapshot.copilot_provider?.external_allowed && !demo && <small>Arquivo próprio: processamento e síntese somente locais.</small>}
        </div>
      )}
      {demo && (
        <label className="copilot-preview-control">
          Estado visual da prévia
          <SelectField
            label="Estado visual do Copilot na prévia"
            value={previewState}
            options={previewStates}
            onChange={(value) => setPreviewState(value as PreviewCopilotState)}
          />
        </label>
      )}
      <div className="copilot-conversation" role="log" aria-live="polite" ref={conversationRef}>
        {snapshot?.deterministic_insights?.length ? (
          <section className="copilot-insights" aria-label="Insights determinísticos">
            <span className="assistant-eyebrow">INDICADORES CALCULADOS · SEM IA DE TEXTO</span>
            {snapshot.deterministic_insights.map((finding, index) => (
              <p key={`${index}-${finding}`}>{finding}</p>
            ))}
          </section>
        ) : (
          <EmptyState
            title={snapshot ? "Sem insights disponíveis" : "Aguardando análise"}
            detail={
              snapshot
                ? "O snapshot atual não contém achados determinísticos."
                : "Os insights aparecem assim que o Python disponibilizar uma análise."
            }
          />
        )}
        {turns.map((turn) => {
          const response = turn.response;
          return <div className="copilot-turn" key={turn.request_id}>
            {turn.question && <div className="chat-message is-user"><p>{turn.question}</p></div>}
            {response && (
          <section className="chat-response">
            <p>{response.answer}</p>
            <EvidenceValues response={response} />
            {response.recommended_actions?.map((action, index) => {
              const matching = candidates.find(
                (candidate) =>
                  action.region_id !== null &&
                  action.region_id !== undefined &&
                  String(candidate.region_id) === String(action.region_id),
              );
              return (
                <div className="copilot-action" key={`${index}-${action.text}`}>
                  <p>{action.text}</p>
                  {matching && (
                    <button
                      type="button"
                      className="button button-quiet"
                      onClick={() => onSelect(String(matching.region_id))}
                    >
                      Localizar região {matching.region_id}
                      <ArrowRight aria-hidden="true" />
                    </button>
                  )}
                </div>
              );
            })}
            {response.limitations?.length ? (
              <p className="response-limitations">{response.limitations.join(" ")}</p>
            ) : null}
            {response.fallback_reason && (
              <p className="response-limitations">
                {response.fallback_reason.startsWith("Arquivo próprio")
                  ? "Arquivo próprio: síntese local, sem envio à IA externa."
                  : "A IA configurada não forneceu uma interpretação validada; síntese local aplicada."}
              </p>
            )}
            {safeDiagnostics(response).length > 0 && (
              <details className="response-diagnostics">
                <summary>Detalhes técnicos</summary>
                <span>{safeDiagnostics(response).join(" · ")}</span>
              </details>
            )}
            <button
              type="button"
              className="button button-quiet"
              onClick={() =>
                onEvent("include_copilot_in_report", {
                  request_id: turn.request_id,
                })
              }
            >
              <FileCheck2 aria-hidden="true" />
              Incluir no relatório
            </button>
          </section>
            )}
            {turn.error && <div className="copilot-state error-state" role="alert">{turn.error}</div>}
            {!response && !turn.error && <div className="copilot-state" role="status"><Activity aria-hidden="true" />Preparando resposta... A análise continua disponível.</div>}
          </div>;
        })}
        {optimistic && <div className="copilot-turn"><div className="chat-message is-user"><p>{optimistic}</p></div><div className="copilot-state" role="status"><Activity aria-hidden="true" />Preparando resposta... A análise continua disponível.</div></div>}
        {error && (
          <div className="copilot-state error-state" role="alert">
            A solicitação não foi concluída. Detalhes seguros podem ser enviados nos diagnostics.
          </div>
        )}
        {!turns.length && !optimistic && !error && (processing || previewState === "processing") && (
          <div className="copilot-state" role="status">
            <Activity aria-hidden="true" />
            Copilot processando; os insights determinísticos continuam disponíveis.
          </div>
        )}
        {!turns.length && !error && demo && previewState === "gemini" && (
          <div className="copilot-state" role="status">
            Estado demonstrativo: Gemini disponível. Nenhuma chamada foi realizada.
          </div>
        )}
        {!turns.length && !error && demo && previewState === "local" && (
          <div className="copilot-state" role="status">
            Estado demonstrativo de síntese local. Esta mensagem não veio do backend.
          </div>
        )}
        {!turns.length && !error && demo && previewState === "error" && (
          <div className="copilot-state error-state" role="status">
            Estado demonstrativo de erro; não houve chamada externa.
          </div>
        )}
        {!turns.length && !error && demo && previewState === "empty" && (
          <div className="copilot-state" role="status">
            Estado demonstrativo: resposta vazia. Nenhuma chamada foi realizada.
          </div>
        )}
      </div>
      <form className="copilot-composer" onSubmit={send}>
        <textarea
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={(event) => {
            if (
              event.key === "Enter" &&
              !event.shiftKey &&
              !event.nativeEvent.isComposing
            ) {
              event.preventDefault();
              event.currentTarget.form?.requestSubmit();
            }
          }}
          placeholder={snapshot ? "Pergunte sobre esta análise..." : "Aguardando análise..."}
          aria-label="Mensagem para o Copilot"
          disabled={!snapshot || busy}
          rows={2}
        />
        <div className="composer-footer">
          <span className="composer-context">
            <Brand compact />
            Contexto da análise ativa
          </span>
          <button
            className="button button-primary send-button"
            type="submit"
            aria-label="Enviar mensagem"
            disabled={!question.trim() || !snapshot || busy}
          >
            <ArrowUp aria-hidden="true" />
          </button>
        </div>
        <p>
          A IA de texto interpreta indicadores já calculados; não mede confiança nem emite diagnóstico.
          {snapshot?.copilot_provider?.external_allowed && !demo
            ? " Em análises públicas, a pergunta sanitizada é enviada ao provedor exibido; números, contatos, links e credenciais reconhecidos são ocultados. Evite dados pessoais ou confidenciais."
            : " A decisão é do especialista; arquivos próprios permanecem locais."}
        </p>
      </form>
    </aside>
  );
}

function ProductivityScreen({
  snapshot,
  well,
  selected,
  statuses,
  notes,
  onSelect,
  onReview,
  onNote,
  onEvent,
  contextKey,
  processing,
  error,
  demo,
}: {
  snapshot: AnalysisSnapshot | null;
  well: string;
  selected: string | null;
  statuses: Record<string, ReviewState>;
  notes: Record<string, string>;
  onSelect: (id: string) => void;
  onReview: (id: string, state: ReviewState) => void;
  onNote: (id: string, note: string) => void;
  onEvent: (type: UIEventType, payload: Record<string, unknown>) => void;
  contextKey: string;
  processing: boolean;
  error: string | null;
  demo: boolean;
}) {
  const candidates = snapshot?.candidates ?? [];
  const current = candidates.find((candidate) => String(candidate.region_id) === selected);
  const [showDeviation, setShowDeviation] = useState(false);
  const reviewedCount = Object.values(statuses).filter((value) => value !== "pending").length;
  const pendingCount = Math.max(0, candidates.length - reviewedCount);
  const coverage =
    snapshot?.integrity?.reconstructed_coverage_percent ??
    snapshot?.integrity?.coverage_gap_percent;
  const [filter, setFilter] = useState("all");
  const filtered = candidates.filter((candidate) => {
    const state = statuses[String(candidate.region_id)] ?? "pending";
    if (filter === "pending") return state === "pending";
    if (filter === "reviewed") return state !== "pending";
    if (filter === "high") return candidate.priority?.toLocaleLowerCase() === "alta";
    return true;
  });
  useEffect(() => setShowDeviation(false), [contextKey]);

  return (
    <div className="page-container">
      <PageHeading
        snapshot={snapshot}
        well={well}
        title="Estação de revisão inteligente"
        subtitle="Transforme evidências em decisões. Revise apenas o que os dados sustentam."
        tag="PRODUTIVIDADE"
      />
      {snapshot ? (
        <>
          <div className="metrics-grid">
            <div className="metric">
              <div>
                <span className="metric-label">Progresso da revisão</span>
                <strong>
                  {candidates.length
                    ? `${Math.round((reviewedCount / candidates.length) * 100)}%`
                    : "—"}
                  <span className="metric-suffix">
                    {reviewedCount} de {candidates.length} candidatas
                  </span>
                </strong>
                <div className={`progress-bar progress-${reviewedCount ? "25" : "0"}`}>
                  <span style={{ width: `${candidates.length ? (reviewedCount / candidates.length) * 100 : 0}%` }} />
                </div>
              </div>
              <span className="metric-icon">
                <FileCheck2 aria-hidden="true" />
              </span>
            </div>
            <div className="metric">
              <div>
                <span className="metric-label">Candidatas à revisão</span>
                <strong>{String(pendingCount).padStart(2, "0")}</strong>
                <span className="metric-bottom">Fornecidas pela análise ativa</span>
              </div>
              <span className="metric-icon warning-icon">
                <ScanLine aria-hidden="true" />
              </span>
            </div>
            <div className="metric">
              <div>
                <span className="metric-label">Cobertura reconstruída</span>
                <strong>{typeof coverage === "number" ? `${formatNumber(coverage, 1)}%` : "—"}</strong>
                <span className="metric-bottom">Não representa precisão</span>
              </div>
              <span className="metric-icon">
                <ShieldCheck aria-hidden="true" />
              </span>
            </div>
            <div className="metric">
              <div>
                <span className="metric-label">Modelo ativo</span>
                <strong className="model-metric">{modelName(snapshot)}</strong>
                <span className="metric-bottom">Fonte Python</span>
              </div>
              <span className="metric-icon">
                <Activity aria-hidden="true" />
              </span>
            </div>
          </div>
          <div className="insight-band">
            <span className="insight-icon">
              <Info aria-hidden="true" />
            </span>
            <div>
              <strong>Revisão especializada.</strong>
              <span> As regiões sinalizadas são candidatas, não diagnósticos.</span>
            </div>
            <button
              type="button"
              className="button button-quiet"
              disabled={!candidates.length}
              onClick={() => candidates[0] && onSelect(String(candidates[0].region_id))}
            >
              Abrir fila de revisão
              <ArrowRight aria-hidden="true" />
            </button>
          </div>
          <div className="review-workspace" id="review-workspace">
            <section className="review-image-panel">
              <div className="panel-heading">
                <div>
                  <h2>{showDeviation ? "Mapa de desvios" : "Imagem acústica"}</h2>
                  <span>Visualização recebida do Python</span>
                </div>
                <span className="outline-tag">
                  {snapshot.interval
                    ? `${formatDepth(snapshot.interval.from, snapshot.interval.unit)} – ${formatDepth(snapshot.interval.to, snapshot.interval.unit)}`
                    : "Intervalo não informado"}
                </span>
              </div>
              <div className="image-toolbar">
                <span className="outline-tag">{showDeviation ? "Indicador disponível" : "Imagem ativa"}</span>
                <button
                  type="button"
                  className="button button-quiet"
                  aria-label={showDeviation ? "Mostrar imagem acústica" : "Mostrar mapa de desvios"}
                  onClick={() => setShowDeviation((current) => !current)}
                >
                  <Focus aria-hidden="true" />
                </button>
              </div>
              <AcousticView
                snapshot={snapshot}
                imageKey={showDeviation ? "deviation" : snapshot.images?.reviewed ? "reviewed" : "original"}
                selectedId={selected}
                onSelect={onSelect}
              />
              <div className="image-caption">
                <span className="status-dot" />
                {candidates.length} candidatas à revisão
                <span>{demo ? "Fixture demonstrativa" : "Fonte Python"}</span>
              </div>
            </section>
            <section className="region-panel">
              <div className="panel-heading">
                <div className="queue-heading">
                  <h2>Fila de revisão</h2>
                  <span className="count-tag">{candidates.length}</span>
                </div>
                <SelectField
                  label="Filtrar fila"
                  value={filter}
                  options={[
                    { value: "all", label: "Todas" },
                    { value: "high", label: "Alta prioridade" },
                    { value: "pending", label: "Pendentes" },
                    { value: "reviewed", label: "Revisadas" },
                  ]}
                  onChange={setFilter}
                />
              </div>
              {filtered.length ? (
                <div className="review-queue">
                  {filtered.map((candidate) => {
                    const id = String(candidate.region_id);
                    return (
                      <button
                        className={`queue-item ${selected === id ? "selected" : ""}`}
                        key={id}
                        onClick={() => onSelect(id)}
                        type="button"
                      >
                        <span className="region-number">{candidateDisplayId(candidate)}</span>
                        <span className="queue-text">
                          <strong>{getCandidateLabel(candidate)}</strong>
                          <span>
                            {formatDepth(candidate.depth_from, snapshot.interval?.unit)} –{" "}
                            {formatDepth(candidate.depth_to, snapshot.interval?.unit)}
                          </span>
                        </span>
                        <span className="priority-badge">
                          {statuses[id] === "approved"
                            ? "Revisada"
                            : statuses[id] === "open"
                              ? "Em aberto"
                              : candidate.priority ?? "Pendente"}
                        </span>
                        <ArrowRight aria-hidden="true" />
                      </button>
                    );
                  })}
                </div>
              ) : (
                <EmptyState title="Fila vazia" detail="Nenhuma candidata corresponde ao filtro." />
              )}
              {current ? (
                <div className="region-detail">
                  <div className="detail-heading">
                    <span className="detail-eyebrow">CANDIDATA SELECIONADA</span>
                    <span className="priority-badge">{current.priority ?? "Prioridade não informada"}</span>
                  </div>
                  <h2>
                    <span>{candidateDisplayId(current)}</span>
                    {getCandidateLabel(current)}
                  </h2>
                  <div className="region-depth">
                    <ScanLine aria-hidden="true" />
                    {formatDepth(current.depth_from, snapshot.interval?.unit)} –{" "}
                    {formatDepth(current.depth_to, snapshot.interval?.unit)}
                  </div>
                  <p className="detail-description">
                    {current.message ?? "Sem justificativa adicional no snapshot."}
                  </p>
                  {current.evidence && <div className="evidence-row">{current.evidence}</div>}
                  <label className="specialist-note">
                    <span>Observações do especialista <span>Opcional</span></span>
                    <textarea
                      placeholder="Registre sua observação nesta sessão..."
                      value={notes[String(current.region_id)] ?? ""}
                      onChange={(event) => onNote(String(current.region_id), event.target.value)}
                      onBlur={() =>
                        onEvent("save_note", {
                          region_id: current.region_id,
                          note: notes[String(current.region_id)] ?? "",
                          context_key: contextKey,
                        })
                      }
                      aria-label="Observações do especialista"
                    />
                  </label>
                  <div className="review-actions">
                    <button
                      className="button button-outline"
                      onClick={() => onReview(String(current.region_id), "open")}
                      type="button"
                      disabled={statuses[String(current.region_id)] === "open"}
                    >
                      <Clock3 aria-hidden="true" />
                      Manter em aberto
                    </button>
                    <button
                      className="button button-primary"
                      onClick={() => onReview(String(current.region_id), "approved")}
                      type="button"
                      disabled={statuses[String(current.region_id)] === "approved"}
                    >
                      <Check aria-hidden="true" />
                      Marcar revisada
                    </button>
                  </div>
                  <p className="responsibility-note">
                    <Info aria-hidden="true" />
                    A decisão final é do especialista.
                  </p>
                </div>
              ) : (
                <EmptyState title="Nenhuma região selecionada" detail="Selecione uma candidata válida na fila." />
              )}
            </section>
            <CopilotPanel
              snapshot={snapshot}
              well={well}
              contextKey={contextKey}
              selected={selected}
              candidates={candidates}
              onSelect={onSelect}
              onEvent={onEvent}
              processing={processing}
              error={error}
              demo={demo}
            />
          </div>
          <div className="session-footer">
            <span><span className="status-dot" />Sessão de revisão</span>
            <span>
              {reviewedCount} revisadas <span>·</span> {pendingCount} pendentes
            </span>
            <span>Alterações mantidas nesta sessão visual</span>
          </div>
        </>
      ) : (
        <EmptyState
          title={processing ? "Análise em processamento" : error ? "Falha ao carregar análise" : "Aguardando análise"}
          detail={
            processing
              ? "Os resultados serão exibidos assim que o Python concluir a análise."
              : error
                ? "A solicitação não foi concluída. Consulte os detalhes seguros do diagnóstico."
                : "Selecione um poço, arquivo e intervalo. Alertas e métricas só serão exibidos quando enviados pelo Python."
          }
        />
      )}
    </div>
  );
}

function AppFooter({ demo }: { demo: boolean }) {
  return (
    <footer className="global-footer">
      <span>
        <ShieldCheck aria-hidden="true" />
        GeoNexo · Inteligência que revela o invisível
      </span>
      <span>
        {demo ? "Prévia visual — dados demonstrativos" : "Python como fonte de verdade"}
        <span className="footer-separator">|</span>
        React · Vite
      </span>
    </footer>
  );
}

export function App({
  snapshot,
  mode = "streamlit",
  wellOptions,
  filesByWell,
  intervalsByFile,
  processing = false,
  error = null,
  onEvent,
}: AppProps) {
  const demo = mode === "preview";
  const [screen, setScreen] = useState<Screen>(snapshot?.preferred_screen ?? "productivity");
  const [well, setWell] = useState(snapshot?.well_id ?? wellOptions?.[0] ?? "");
  const [file, setFile] = useState(snapshot?.source_file ?? "");
  const [interval, setInterval] = useState<Interval | undefined>(snapshot?.interval);
  const [selected, setSelected] = useState<string | null>(
    candidateId(snapshot?.candidates?.[0]),
  );
  const [statuses, setStatuses] = useState<Record<string, ReviewState>>({});
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [modal, setModal] = useState<"import" | "report" | null>(null);
  const [modeOverride, setModeOverride] = useState<AnalysisMode | null>(null);
  const [importName, setImportName] = useState("");
  const wells = useMemo(
    () =>
      [
        ...new Set(
          wellOptions ??
            snapshot?.available_wells ??
            (snapshot ? [snapshot.well_id] : []),
        ),
      ],
    [demo, snapshot?.available_wells, snapshot?.well_id, wellOptions],
  );
  const activeSnapshot =
    snapshot &&
    well === snapshot.well_id &&
    file === snapshot.source_file &&
    interval?.from === snapshot.interval?.from &&
    interval?.to === snapshot.interval?.to
      ? snapshot
      : null;
  const availableFiles =
    filesByWell?.[well] ??
    (snapshot?.well_id === well
      ? snapshot.available_files ?? [snapshot.source_file]
      : []);
  const availableIntervals =
    intervalsByFile?.[`${well}|${file}`] ??
    (activeSnapshot
      ? activeSnapshot.available_intervals ?? (activeSnapshot.interval ? [activeSnapshot.interval] : [])
      : []);
  const contextKey = makeContextKey(well, file, interval, activeSnapshot?.analysis_id);
  const parameterMode = activeSnapshot?.parameters?.mode;
  const currentMode =
    modeOverride ??
    activeSnapshot?.analysis_mode ??
    (parameterMode === "Lacuna simulada"
      ? "simulated_gap"
      : parameterMode === "Imagem original"
        ? "complete"
        : "natural_gap");
  const candidates = activeSnapshot?.candidates ?? [];

  useEffect(() => {
    if (snapshot) {
      setWell(snapshot.well_id);
      setFile(snapshot.source_file);
      setInterval(snapshot.interval);
      setSelected(candidateId(snapshot.candidates?.[0]));
      setModeOverride(null);
    }
  }, [
    snapshot?.analysis_id,
    snapshot?.well_id,
    snapshot?.source_file,
    snapshot?.interval?.from,
    snapshot?.interval?.to,
    snapshot?.interval?.unit,
  ]);

  useEffect(() => {
    setSelected(candidateId(activeSnapshot?.candidates?.[0]));
    setStatuses(Object.fromEntries((activeSnapshot?.candidates ?? []).map((candidate) => [
      String(candidate.region_id),
      candidate.review_state === "Revisado" ? "approved" : candidate.review_state === "Em aberto" ? "open" : "pending",
    ])));
    setNotes(Object.fromEntries((activeSnapshot?.candidates ?? []).map((candidate) => [
      String(candidate.region_id), candidate.observation ?? "",
    ])));
    setModeOverride(null);
  }, [contextKey]);

  const send = (
    type: UIEventType,
    payload: Record<string, unknown>,
    context = contextKey,
    analysisId: string | null = activeSnapshot?.analysis_id ?? null,
  ) => {
    onEvent?.(eventFor(activeSnapshot, context, type, payload, analysisId));
  };

  const changeWell = (value: string) => {
    setWell(value);
    const nextFile =
      snapshot?.well_id === value
        ? snapshot.source_file
        : filesByWell?.[value]?.[0] ?? "";
    const nextInterval =
      snapshot?.well_id === value
        ? snapshot.interval
        : intervalsByFile?.[`${value}|${nextFile}`]?.[0];
    setFile(nextFile);
    setInterval(nextInterval);
    setScreen("reconstruction");
    const targetContext = makeContextKey(value, nextFile, nextInterval, undefined);
    send("select_well", { well_id: value }, targetContext, null);
  };

  const changeFile = (value: string) => {
    setFile(value);
    setScreen("reconstruction");
    const nextInterval =
      snapshot?.well_id === well && snapshot.source_file === value
        ? snapshot.interval
        : intervalsByFile?.[`${well}|${value}`]?.[0];
    setInterval(nextInterval);
    const targetContext = makeContextKey(well, value, nextInterval, undefined);
    send("select_file", { source_file: value }, targetContext, null);
  };

  const changeInterval = (value: Interval) => {
    setInterval(value);
    setScreen("reconstruction");
    const targetContext = makeContextKey(well, file, value, undefined);
    send("select_interval", { interval: value }, targetContext, null);
  };

  const selectCandidate = (id: string) => {
    const exists = candidates.some((candidate) => String(candidate.region_id) === id);
    if (!exists) return;
    setSelected(id);
    send("select_region", { region_id: id });
  };

  const reviewCandidate = (id: string, state: ReviewState) => {
    if (!candidates.some((candidate) => String(candidate.region_id) === id)) return;
    setStatuses((current) => ({ ...current, [id]: state }));
    send("review_region", { region_id: id, state });
  };

  const saveNote = (id: string, note: string) => {
    if (!candidates.some((candidate) => String(candidate.region_id) === id)) return;
    setNotes((current) => ({ ...current, [id]: note }));
  };

  const onCopilotEvent = (type: UIEventType, payload: Record<string, unknown>) => {
    send(type, payload);
  };

  const requestImport = () => {
    send("import_csv", { file_name: importName || null }, contextKey, null);
    setModal(null);
    setImportName("");
  };

  const requestReport = () => {
    send("export_report", { analysis_id: activeSnapshot?.analysis_id ?? null });
    setModal(null);
  };

  let content: ReactNode;
  if (screen === "reconstruction" || screen === "uncertainty") {
    content = (
      <ScientificScreen
        snapshot={activeSnapshot}
        well={well}
        uncertainty={screen === "uncertainty"}
        mode={currentMode}
        onEvent={(type, payload) => {
          if (type === "run_analysis" && payload.analysis_mode) {
            setModeOverride(payload.analysis_mode as AnalysisMode);
          }
          send(type, payload, contextKey, type === "run_analysis" ? null : undefined);
        }}
        contextKey={contextKey}
        demo={demo}
        processing={processing}
        error={error}
      />
    );
  } else {
    content = (
      <ProductivityScreen
        snapshot={activeSnapshot}
        well={well}
        selected={selected}
        statuses={statuses}
        notes={notes}
        onSelect={selectCandidate}
        onReview={reviewCandidate}
        onNote={saveNote}
        onEvent={onCopilotEvent}
        contextKey={contextKey}
        processing={processing}
        error={error}
        demo={demo}
      />
    );
  }

  const candidatesForAction = activeSnapshot?.candidates ?? [];
  const validSelected = selected
    ? candidatesForAction.some((candidate) => String(candidate.region_id) === selected)
    : false;

  return (
    <div className="app-shell">
      {demo && <div className="preview-banner">Prévia visual — dados demonstrativos</div>}
      <Header
        snapshot={activeSnapshot}
        well={well}
        file={file}
        interval={interval}
        files={availableFiles}
        intervals={availableIntervals}
        wells={wells}
        onWell={changeWell}
        onFile={changeFile}
        onInterval={changeInterval}
        onImport={() => setModal("import")}
        onReport={() => setModal("report")}
        onRun={() => send("run_analysis", { well_id: well, source_file: file }, contextKey, null)}
      />
      <div className="navigation-band">
        <ScreenNav screen={screen} onChange={setScreen} />
        <div className="nav-context">
          <div className="header-model">
            <span className="status-dot" />
            <span>
              {modelName(activeSnapshot)}
            </span>
          </div>
          <div className="demo-status">
            <span className={`analysis-status ${activeSnapshot ? "is-ready" : ""}`}>
              {processing
                ? "Análise em processamento"
                : error
                  ? "Falha na análise"
                  : activeSnapshot
                    ? "Análise disponível"
                    : "Aguardando análise"}
            </span>
            {demo && <span className="demo-tag">DEMO</span>}
          </div>
        </div>
      </div>
      <main>
        {content}
        {screen === "productivity" && activeSnapshot && validSelected && (
          <div className="visually-hidden" aria-live="polite">
            Região selecionada {selected}
          </div>
        )}
      </main>
      <AppFooter demo={demo} />
      <Dialog.Root open={modal !== null} onOpenChange={(open) => !open && setModal(null)}>
        <Dialog.Portal>
          <Dialog.Overlay className="dialog-overlay" />
          <Dialog.Content className="dialog-content">
            <div className="dialog-heading">
              <div>
                <Dialog.Title>{modal === "import" ? "Importar CSV" : "Exportar relatório"}</Dialog.Title>
                <Dialog.Description>
                  {modal === "import"
                    ? "O processamento e a validação pertencem ao Python. Nenhum arquivo sai do navegador nesta prévia."
                    : "Solicite a exportação ao Python; o React não gera métricas ou relatórios científicos."}
                </Dialog.Description>
              </div>
              <Dialog.Close asChild>
                <button className="button button-quiet" aria-label="Fechar" type="button">
                  <X aria-hidden="true" />
                </button>
              </Dialog.Close>
            </div>
            {modal === "import" ? (
              <div className="dialog-body">
                <label className="upload-zone">
                  <Upload aria-hidden="true" />
                  <strong>{importName || "Selecionar arquivo CSV"}</strong>
                  <span>Somente CSV compatível com o contrato científico</span>
                  <input
                    type="file"
                    accept=".csv,text/csv"
                    aria-label="Selecionar arquivo CSV"
                    onChange={(event) => setImportName(event.target.files?.[0]?.name ?? "")}
                  />
                </label>
                <button
                  className="button button-primary"
                  type="button"
                  disabled={!importName}
                  onClick={requestImport}
                >
                  Solicitar validação ao Python
                </button>
              </div>
            ) : (
              <div className="dialog-body">
                <div className="report-preview">
                  <strong>{activeSnapshot?.well_id ?? "Sem análise"} · relatório</strong>
                  <p>{activeSnapshot?.analysis_id ?? "Nenhum analysis_id disponível"}</p>
                  <p>{Object.keys(notes).length} observações nesta sessão</p>
                </div>
                <button
                  className="button button-primary"
                  type="button"
                  disabled={!activeSnapshot}
                  onClick={requestReport}
                >
                  <FileText aria-hidden="true" />
                  Solicitar exportação ao Python
                </button>
              </div>
            )}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
