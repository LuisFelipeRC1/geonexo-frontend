import { useEffect, useRef, useState } from "react";
import type Plotly from "plotly.js-gl3d-dist-min";
import { Download, RotateCcw, ZoomIn, ZoomOut } from "lucide-react";
import type { CylinderPreview } from "./contracts";

type PlotlyModule = typeof Plotly;
const initialCamera = { eye: { x: 1.6, y: 1.45, z: 0.85 } };

export function CylinderView({ preview }: { preview: CylinderPreview }) {
  const chartRef = useRef<HTMLDivElement>(null);
  const plotlyRef = useRef<PlotlyModule | null>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const chart = chartRef.current;
    if (!chart) return;
    setReady(false);
    setError(false);
    import("plotly.js-gl3d-dist-min")
      .then(async ({ default: plotly }) => {
        if (cancelled) return;
        plotlyRef.current = plotly;
        await plotly.react(
          chart,
          preview.figure.data as Plotly.Data[],
          preview.figure.layout as Partial<Plotly.Layout>,
          { responsive: true, scrollZoom: true, displayModeBar: false, displaylogo: false },
        );
        if (!cancelled) setReady(true);
      })
      .catch(() => { if (!cancelled) setError(true); });
    return () => { cancelled = true; };
  }, [preview.figure]);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    const observer = new ResizeObserver(() => {
      if (plotlyRef.current && ready) plotlyRef.current.Plots.resize(chart);
    });
    observer.observe(chart);
    return () => observer.disconnect();
  }, [ready]);

  useEffect(() => () => {
    if (chartRef.current && plotlyRef.current) plotlyRef.current.purge(chartRef.current);
  }, []);

  const moveCamera = (rotation: number, zoom: number) => {
    const chart = chartRef.current as (HTMLDivElement & { _fullLayout?: { scene?: { camera?: { eye?: { x: number; y: number; z: number } } } } }) | null;
    if (!chart || !plotlyRef.current) return;
    const eye = chart._fullLayout?.scene?.camera?.eye ?? initialCamera.eye;
    const radians = rotation * Math.PI / 180;
    const radius = Math.hypot(eye.x, eye.y) * zoom;
    const angle = Math.atan2(eye.y, eye.x) + radians;
    void plotlyRef.current.relayout(chart, {
      "scene.camera.eye": { x: radius * Math.cos(angle), y: radius * Math.sin(angle), z: eye.z * zoom },
    } as Partial<Plotly.Layout>);
  };

  const resetCamera = () => {
    if (chartRef.current && plotlyRef.current) {
      void plotlyRef.current.relayout(chartRef.current, { "scene.camera": initialCamera } as Partial<Plotly.Layout>);
    }
  };

  const exportImage = () => {
    if (chartRef.current && plotlyRef.current) {
      void plotlyRef.current.downloadImage(chartRef.current, {
        format: "png", filename: "geonexo-cilindro-3d", scale: 2,
      });
    }
  };

  return (
    <div className="cylinder-chart-wrap">
      <div className="cylinder-chart-toolbar" aria-label="Controles da visualização 3D">
        <button type="button" onClick={() => moveCamera(-30, 1)} disabled={!ready} aria-label="Girar 30 graus à esquerda">↶</button>
        <button type="button" onClick={() => moveCamera(30, 1)} disabled={!ready} aria-label="Girar 30 graus à direita">↷</button>
        <button type="button" onClick={() => moveCamera(0, 0.8)} disabled={!ready} aria-label="Aproximar"><ZoomIn aria-hidden="true" /></button>
        <button type="button" onClick={() => moveCamera(0, 1.25)} disabled={!ready} aria-label="Afastar"><ZoomOut aria-hidden="true" /></button>
        <button type="button" onClick={resetCamera} disabled={!ready} aria-label="Restaurar visão"><RotateCcw aria-hidden="true" /></button>
        <button type="button" onClick={exportImage} disabled={!ready} aria-label="Exportar imagem 3D em PNG"><Download aria-hidden="true" /></button>
      </div>
      <div ref={chartRef} className="cylinder-chart" role="img" aria-label={`Projeção cilíndrica esquemática da análise: ${preview.layer}`} aria-describedby="cylinder-reading" />
      {!ready && !error && <div className="cylinder-chart-status" role="status">Preparando visualização 3D…</div>}
      {error && <div className="cylinder-chart-status" role="alert">Não foi possível carregar o gráfico 3D. Volte à visão 2D ou tente novamente.</div>}
    </div>
  );
}
