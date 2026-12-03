import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { demoSnapshot } from "./demoFixture";
import type { AnalysisSnapshot } from "./contracts";

vi.mock("./CylinderView", () => ({ CylinderView: () => <div data-testid="inline-cylinder" /> }));

function openScreen(name: string) {
  fireEvent.click(screen.getByRole("button", { name }));
}

afterEach(cleanup);

describe("premium frontend preview and contracts", () => {
  it("starts the real guided experiment and distinguishes the scientific model from text AI", () => {
    const integrated: AnalysisSnapshot = {
      ...demoSnapshot,
      preferred_screen: "reconstruction",
      copilot_provider: { provider: "Groq", model: "openai/gpt-oss-20b", external_allowed: true },
    };
    render(<App snapshot={integrated} mode="streamlit" />);
    expect(screen.getByRole("heading", { name: "Reconstrução de imagens acústicas" })).toBeTruthy();
    openScreen("Produtividade");
    expect(screen.getByText(/IA de texto:/)).toBeTruthy();
    expect(screen.getByText(/openai\/gpt-oss-20b/)).toBeTruthy();
    expect(screen.getByText(/SEM IA DE TEXTO/)).toBeTruthy();
  });
  it("replaces the 2D comparison with an accessible inline 3D view", () => {
    const active: AnalysisSnapshot = {
      ...demoSnapshot,
      preferred_screen: "reconstruction",
      analysis_mode: "simulated_gap",
      source_revision: "public-waid-revision",
      reconstruction_performed: true,
      risk_db: [[0.5]],
    };
    const send = vi.fn();
    const { rerender } = render(<App snapshot={active} mode="streamlit" onEvent={send} />);
    expect(screen.getByRole("button", { name: "Visão 2D" }).getAttribute("aria-pressed")).toBe("true");
    fireEvent.click(screen.getByRole("button", { name: "Visão 3D" }));
    expect(send).toHaveBeenCalledWith(expect.objectContaining({ type: "set_cylinder_view", analysis_id: active.analysis_id, payload: { view: "3d" } }));
    rerender(<App snapshot={{ ...active, cylinder_preview: { figure: { data: [], layout: {} }, layer: "Textura acústica", alerts: true } }} mode="streamlit" onEvent={send} />);
    expect(screen.getByTestId("inline-cylinder")).toBeTruthy();
    expect(screen.queryByText("Reconstrução OpenCV")).toBeNull();
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.getByRole("button", { name: "Visão 3D" }).getAttribute("aria-pressed")).toBe("true");
    fireEvent.click(screen.getByRole("button", { name: /Voltar à visão 2D/ }));
    expect(send).toHaveBeenCalledWith(expect.objectContaining({ type: "set_cylinder_view", payload: { view: "2d" } }));
    expect(screen.getAllByRole("button", { name: /Reconstrução|Incerteza|Produtividade/ }).length).toBeGreaterThanOrEqual(3);
  });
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

  it("opens a larger image viewer without changing the source image", () => {
    const withImage: AnalysisSnapshot = {
      ...demoSnapshot,
      images: { original: "data:image/png;base64,ZmFrZQ==" },
    };
    render(<App snapshot={withImage} mode="streamlit" />);
    openScreen("Reconstrução");

    fireEvent.click(screen.getByRole("button", { name: "Ampliar imagem · Original verdadeiro" }));

    expect(screen.getByRole("dialog")).toBeTruthy();
    expect(screen.getByRole("img", { name: "Imagem ampliada: Original verdadeiro" }).getAttribute("src")).toBe(
      "data:image/png;base64,ZmFrZQ==",
    );
    expect(screen.getByText("Visualização ampliada sem alterar a proporção da imagem.")).toBeTruthy();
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

  it("keeps the four scientific panels and only shows measured imagery for a complete image", () => {
    const complete: AnalysisSnapshot = {
      ...demoSnapshot,
      analysis_id: "complete-image",
      analysis_mode: "complete",
      reference_available: false,
      reconstruction_performed: false,
      integrity: {
        total: 11520,
        measured: 11520,
        missing: 0,
        accepted: 0,
        open: 0,
      },
      images: { original: "data:image/png;base64,b3JpZ2luYWw=" },
    };
    const { container } = render(<App snapshot={complete} mode="streamlit" />);
    openScreen("Reconstrução");

    expect(screen.getByRole("heading", { name: "Imagem medida" })).toBeTruthy();
    expect(container.querySelectorAll(".scientific-panel")).toHaveLength(4);
    expect(container.querySelector('img[alt*="original"]')?.getAttribute("src")).toBe(
      "data:image/png;base64,b3JpZ2luYWw=",
    );
    expect(screen.getAllByText("Reconstrução não necessária").length).toBeGreaterThan(0);
    expect(screen.queryByRole("button", { name: "Executar reconstrução" })).toBeNull();
  });

  it("does not request reconstruction for a natural-gap interval with no missing measurements", () => {
    const completeNaturalInterval: AnalysisSnapshot = {
      ...demoSnapshot,
      analysis_id: "natural-gap-empty",
      analysis_mode: "natural_gap",
      reference_available: false,
      reconstruction_performed: false,
      integrity: {
        total: 11520,
        measured: 11520,
        missing: 0,
        accepted: 0,
        open: 0,
      },
      images: { original: "data:image/png;base64,b3JpZ2luYWw=" },
    };
    const { container } = render(<App snapshot={completeNaturalInterval} mode="streamlit" />);
    openScreen("Reconstrução");

    expect(container.querySelectorAll(".scientific-panel")).toHaveLength(4);
    expect(screen.getByText("Este intervalo não contém lacunas naturais; a reconstrução não é necessária.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Executar reconstrução" })).toBeNull();
  });

  it("does not report zero accepted or open positions before reconstructing a real natural gap", () => {
    const pendingNaturalGap: AnalysisSnapshot = {
      ...demoSnapshot,
      analysis_id: "natural-gap-pending",
      analysis_mode: "natural_gap",
      reference_available: false,
      reconstruction_performed: false,
      integrity: {
        total: 11520,
        measured: 11160,
        missing: 360,
        accepted: 0,
        open: 0,
      },
      images: { original: "data:image/png;base64,b3JpZ2luYWw=" },
    };
    const { container } = render(<App snapshot={pendingNaturalGap} mode="streamlit" />);
    openScreen("Reconstrução");

    const metrics = container.querySelectorAll(".science-summary strong");
    expect(metrics[1].textContent).toBe("—");
    expect(metrics[2].textContent).toBe("—");
    expect(screen.getByRole("button", { name: "Executar reconstrução" })).toBeTruthy();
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
    expect(screen.getByText("Interpretação complementar.")).toBeTruthy();
    expect(container.querySelector(".response-origin")).toBeNull();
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
      payload: { request_id: "legacy" },
    });
  });

  it("keeps each Copilot answer below its question while the next answer is pending", () => {
    const snapshot: AnalysisSnapshot = {
      ...demoSnapshot,
      copilot_pending: true,
      copilot_history: [
        { request_id: "first", question: "Primeira pergunta", response: { answer: "Primeira resposta", origin: "Groq" } },
        { request_id: "second", question: "Segunda pergunta", response: null },
      ],
    };
    const { container } = render(<App snapshot={snapshot} mode="streamlit" />);
    openScreen("Produtividade");
    const turns = container.querySelectorAll(".copilot-turn");
    expect(turns).toHaveLength(2);
    expect(turns[0].textContent).toContain("Primeira pergunta");
    expect(turns[0].textContent).toContain("Primeira resposta");
    expect(turns[1].textContent).toContain("Segunda pergunta");
    expect(turns[1].textContent).toContain("Preparando resposta");
    expect(screen.getByRole("textbox", { name: "Mensagem para o Copilot" }).hasAttribute("disabled")).toBe(true);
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
    expect(screen.getByText("O que devo revisar primeiro?")).toBeTruthy();
  });

  it("sends Copilot questions with Enter and leaves Shift+Enter available for newlines", () => {
    const onEvent = vi.fn();
    render(<App snapshot={demoSnapshot} mode="preview" onEvent={onEvent} />);
    const composer = screen.getByRole("textbox", { name: "Mensagem para o Copilot" });
    fireEvent.change(composer, { target: { value: "Analise este poço" } });

    fireEvent.keyDown(composer, { key: "Enter", code: "Enter" });

    expect(onEvent).toHaveBeenCalledWith(
      expect.objectContaining({
        type: "ask_copilot",
        payload: expect.objectContaining({ question: "Analise este poço" }),
      }),
    );

    fireEvent.change(composer, { target: { value: "Outra pergunta" } });
    const shiftEnter = new KeyboardEvent("keydown", {
      key: "Enter",
      code: "Enter",
      shiftKey: true,
      bubbles: true,
      cancelable: true,
    });
    composer.dispatchEvent(shiftEnter);

    expect(shiftEnter.defaultPrevented).toBe(false);
    expect(onEvent).toHaveBeenCalledTimes(1);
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

    expect(screen.getByText("Resposta determinística fornecida pelo Python.")).toBeTruthy();
    expect(screen.queryByText("Síntese local · sem IA externa")).toBeNull();
    expect(screen.getByText("A IA configurada não forneceu uma interpretação validada; síntese local aplicada.")).toBeTruthy();
    expect(screen.getByText(/failure_category: http_503/)).toBeTruthy();
    expect(screen.queryByText("must-not-render")).toBeNull();
  });
});
