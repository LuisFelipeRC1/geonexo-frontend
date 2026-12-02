import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { demoSnapshot } from "./demoFixture";
import type { AnalysisSnapshot } from "./contracts";

function openScreen(name: string) {
  fireEvent.click(screen.getByRole("button", { name }));
}

afterEach(cleanup);

describe("premium frontend preview and contracts", () => {
  it("navigates between the three screens without losing the selected candidate", () => {
    render(<App snapshot={demoSnapshot} mode="preview" />);

    fireEvent.click(screen.getByRole("button", { name: /02 Estimativa em área ausente/ }));
    openScreen("Reconstrução");
    expect(screen.getByRole("heading", { name: "Reconstrução de imagens acústicas" })).toBeTruthy();
    openScreen("Produtividade");

    expect(screen.getByRole("heading", { name: /02 Estimativa em área ausente/ })).toBeTruthy();
  });

  it("shows a real empty state rather than demo metrics without a snapshot", () => {
    render(<App snapshot={null} mode="streamlit" />);

    expect(screen.getByRole("status").textContent).toContain("Aguardando análise");
    expect(screen.getByText(/Alertas e métricas só serão exibidos/)).toBeTruthy();
    expect(screen.queryByText("96,8%")).toBeNull();
  });

  it("distinguishes loading and request errors from the empty state", () => {
    const { rerender } = render(<App snapshot={null} processing mode="streamlit" />);
    expect(screen.getByRole("status").textContent).toContain("Análise em processamento");

    rerender(<App snapshot={null} error="safe error" mode="streamlit" />);
    expect(screen.getByRole("status").textContent).toContain("Falha ao carregar análise");
  });

  it("renders images delivered in the Python snapshot without a demo substitute", () => {
    const withImage: AnalysisSnapshot = {
      ...demoSnapshot,
      images: { original: "data:image/png;base64,ZmFrZQ==" },
    };
    const { container } = render(<App snapshot={withImage} mode="streamlit" />);
    openScreen("Reconstrução");

    const image = container.querySelector('img[alt*="original"]');
    expect(image?.getAttribute("src")).toBe("data:image/png;base64,ZmFrZQ==");
    expect(screen.queryByText(/Fixture demonstrativa/)).toBeNull();
  });

  it("omits reference error metrics for natural gaps even when stale metrics exist", () => {
    const naturalGap: AnalysisSnapshot = {
      ...demoSnapshot,
      analysis_id: "natural-gap",
      analysis_mode: "natural_gap",
      reference_available: false,
    };
    render(<App snapshot={naturalGap} mode="streamlit" />);
    openScreen("Reconstrução");

    expect(screen.getByText("Sem referência verdadeira.")).toBeTruthy();
    expect(screen.getAllByText("N/D").length).toBeGreaterThan(0);
    expect(screen.queryByText("0,032")).toBeNull();
  });

  it("shows only measured imagery for a complete image", () => {
    const complete: AnalysisSnapshot = {
      ...demoSnapshot,
      analysis_id: "complete-image",
      analysis_mode: "complete",
      reference_available: false,
    };
    const { container } = render(<App snapshot={complete} mode="streamlit" />);
    openScreen("Reconstrução");

    expect(screen.getByRole("heading", { name: "Imagem medida" })).toBeTruthy();
    expect(container.querySelectorAll(".scientific-panel")).toHaveLength(1);
    expect(screen.queryByRole("heading", { name: "Modelo ativo" })).toBeNull();
  });

  it("renders v2 risk_db as expected absolute error, not confidence", () => {
    const v2: AnalysisSnapshot = {
      ...demoSnapshot,
      analysis_id: "model-v2",
      analysis_mode: "natural_gap",
      model: { version: "U-Net v2" },
      risk_db: [[0.4, 0.6]],
      risk_summary: { mean_db: 0.5, max_db: 0.6, finite_count: 2 },
      images: { uncertainty: "data:image/png;base64,cmlzaw==" },
    };
    const { container } = render(<App snapshot={v2} mode="streamlit" />);
    openScreen("Incerteza");

    expect(screen.getByText("Erro absoluto esperado (dB)")).toBeTruthy();
    expect(screen.getByText(/não é probabilidade/)).toBeTruthy();
    expect(screen.queryByText(/confiança/)).toBeNull();
    expect(container.querySelector('img[alt*="uncertainty"]')?.getAttribute("src")).toBe(
      "data:image/png;base64,cmlzaw==",
    );
  });

  it("uses review policies and evidence values received from Python", () => {
    const onEvent = vi.fn();
    const snapshot: AnalysisSnapshot = {
      ...demoSnapshot,
      review_policies: [{ id: "coverage", label: "Maior cobertura" }],
      review_policy: "coverage",
      images: {
        reviewed: "data:image/png;base64,cmV2aWV3ZWQ=",
        deviation: "data:image/png;base64,ZGV2aWF0aW9u",
      },
      copilot: {
        answer: "Interpretação complementar.",
        origin: "Gemini",
        evidence_values: { "mae-modelo": 0.041 },
        recommended_actions: [{ text: "Revisar a segunda candidata.", region_id: 2 }],
      },
    };
    const { container } = render(<App snapshot={snapshot} mode="streamlit" onEvent={onEvent} />);
    openScreen("Incerteza");

    expect(screen.getByRole("combobox", { name: "Política de revisão" }).textContent).toContain(
      "Maior cobertura",
    );
    openScreen("Produtividade");
    expect(container.querySelector(".response-origin")?.textContent).toBe("Gemini");
    expect(screen.getByText("0,041")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Mostrar mapa de desvios" }));
    expect(container.querySelector('img[alt*="deviation"]')?.getAttribute("src")).toBe(
      "data:image/png;base64,ZGV2aWF0aW9u",
    );
    fireEvent.click(screen.getByRole("button", { name: "Localizar região 2" }));
    expect(screen.getByText("Região selecionada 2")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Incluir no relatório" }));
    expect(onEvent.mock.calls[1][0]).toMatchObject({
      type: "include_copilot_in_report",
      payload: { answer: "Interpretação complementar.", origin: "Gemini" },
    });
  });

  it("emits uniquely identified review and Copilot events tied to the active analysis", () => {
    const onEvent = vi.fn();
    render(<App snapshot={demoSnapshot} mode="preview" onEvent={onEvent} />);

    fireEvent.click(screen.getByRole("button", { name: "Marcar revisada" }));
    fireEvent.change(screen.getByRole("textbox", { name: "Mensagem para o Copilot" }), {
      target: { value: "O que devo revisar primeiro?" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enviar mensagem" }));

    const review = onEvent.mock.calls[0][0];
    const question = onEvent.mock.calls[1][0];
    expect(review).toMatchObject({
      type: "review_region",
      analysis_id: demoSnapshot.analysis_id,
      payload: { region_id: "1", state: "approved" },
    });
    expect(question).toMatchObject({
      type: "ask_copilot",
      analysis_id: demoSnapshot.analysis_id,
      payload: { question: "O que devo revisar primeiro?", selected_region_id: "1" },
    });
    expect(review.event_id).not.toBe(question.event_id);
    expect(review.context_key).toContain(demoSnapshot.well_id);
    expect(screen.getByText(/Pergunta registrada na prévia/)).toBeTruthy();
  });

  it("emits a new analysis request without associating it with a previous analysis id", () => {
    const onEvent = vi.fn();
    render(<App snapshot={demoSnapshot} mode="preview" onEvent={onEvent} />);

    fireEvent.click(screen.getByRole("button", { name: "Analisar" }));

    expect(onEvent.mock.calls[0][0]).toMatchObject({
      type: "run_analysis",
      analysis_id: null,
      payload: { well_id: demoSnapshot.well_id, source_file: demoSnapshot.source_file },
    });
  });

  it("emits a well selection with a unique event and no stale analysis id", async () => {
    const onEvent = vi.fn();
    const originalScrollIntoView = Element.prototype.scrollIntoView;
    Element.prototype.scrollIntoView = () => {};
    render(<App snapshot={demoSnapshot} mode="preview" onEvent={onEvent} />);

    try {
      const wellSelector = screen.getByRole("combobox", { name: "Selecionar poço" });
      fireEvent.keyDown(wellSelector, { key: "ArrowDown", code: "ArrowDown" });
      fireEvent.click(await screen.findByRole("option", { name: "GNX-12" }));

      expect(onEvent.mock.calls[0][0]).toMatchObject({
        type: "select_well",
        analysis_id: null,
        payload: { well_id: "GNX-12" },
      });
      expect(onEvent.mock.calls[0][0].event_id).toBeTruthy();
      expect(screen.getAllByText("Aguardando análise")).toHaveLength(2);
    } finally {
      Element.prototype.scrollIntoView = originalScrollIntoView;
    }
  });

  it("previews the selected Python-supplied policy without applying thresholds in React", async () => {
    const onEvent = vi.fn();
    const originalScrollIntoView = Element.prototype.scrollIntoView;
    Element.prototype.scrollIntoView = () => {};
    render(<App snapshot={demoSnapshot} mode="preview" onEvent={onEvent} />);

    try {
      openScreen("Incerteza");
      const policy = screen.getByRole("combobox", { name: "Política de revisão" });
      fireEvent.keyDown(policy, { key: "ArrowDown", code: "ArrowDown" });
      fireEvent.click(await screen.findByRole("option", { name: "Maior cobertura" }));

      expect(policy.textContent).toContain("Maior cobertura");
      expect(onEvent.mock.calls[0][0]).toMatchObject({
        type: "change_policy",
        analysis_id: demoSnapshot.analysis_id,
        payload: { policy_id: "coverage" },
      });
    } finally {
      Element.prototype.scrollIntoView = originalScrollIntoView;
    }
  });

  it("clears the Copilot conversation when its analysis context is removed", () => {
    const { rerender } = render(<App snapshot={demoSnapshot} mode="preview" />);
    fireEvent.change(screen.getByRole("textbox", { name: "Mensagem para o Copilot" }), {
      target: { value: "Pergunta da análise anterior" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enviar mensagem" }));
    expect(screen.getByText("Pergunta da análise anterior")).toBeTruthy();

    rerender(<App snapshot={null} mode="preview" />);

    expect(screen.queryByText("Pergunta da análise anterior")).toBeNull();
  });

  it("clears old context when the active analysis is replaced", () => {
    const first = { ...demoSnapshot, candidates: demoSnapshot.candidates?.slice(0, 1) };
    const second: AnalysisSnapshot = {
      ...demoSnapshot,
      analysis_id: "replacement-analysis",
      well_id: "GNX-12",
      source_file: "replacement.csv",
      candidates: [
        {
          region_id: 22,
          category: "local_deviation",
          title: "Candidata da nova análise",
        },
      ],
      deterministic_insights: ["Insight da análise substituta."],
    };
    const { rerender } = render(<App snapshot={first} mode="preview" />);
    fireEvent.change(screen.getByRole("textbox", { name: "Observações do especialista" }), {
      target: { value: "nota da análise anterior" },
    });

    rerender(<App snapshot={second} mode="preview" />);

    expect(screen.getByText("Insight da análise substituta.")).toBeTruthy();
    expect(screen.getByRole("heading", { name: /Candidata da nova análise/ })).toBeTruthy();
    expect(screen.queryByDisplayValue("nota da análise anterior")).toBeNull();
    expect(screen.queryByText("Divergência entre métodos")).toBeNull();
  });

  it("marks local fallback correctly and excludes unsafe diagnostic text", () => {
    const withFallback: AnalysisSnapshot = {
      ...demoSnapshot,
      copilot: {
        answer: "Resposta determinística fornecida pelo Python.",
        origin: "Síntese local",
        fallback_reason: "provider_unavailable",
        diagnostics: {
          failure_category: "http_503",
          attempts: 2,
          exception: "must-not-render",
        },
      },
    };
    render(<App snapshot={withFallback} mode="streamlit" />);

    expect(screen.getAllByText("Síntese local")).toHaveLength(2);
    expect(screen.getByText("Provedor configurado indisponível; exibida síntese local.")).toBeTruthy();
    expect(screen.getByText(/failure_category: http_503/)).toBeTruthy();
    expect(screen.queryByText("must-not-render")).toBeNull();
  });
});
