import type {
  AnalysisSnapshot,
  UIEvent,
  UIEventType,
} from "./contracts";

let eventSequence = 0;

export function createUIEvent(
  snapshot: AnalysisSnapshot | null,
  contextKey: string,
  type: UIEventType,
  payload: Record<string, unknown>,
  analysisId: string | null = snapshot?.analysis_id ?? null,
): UIEvent {
  return {
    event_id:
      globalThis.crypto?.randomUUID?.() ??
      `geonexo-${Date.now()}-${++eventSequence}`,
    analysis_id: analysisId,
    context_key: contextKey,
    type,
    created_at: new Date().toISOString(),
    payload,
  };
}

export interface EventTransport {
  send(event: UIEvent): void;
}

export class BrowserDemoAdapter implements EventTransport {
  private readonly eventHistory: UIEvent[] = [];

  send(event: UIEvent): void {
    this.eventHistory.push(event);
  }

  events(): readonly UIEvent[] {
    return this.eventHistory;
  }
}

export class CallbackEventTransport implements EventTransport {
  constructor(private readonly callback: (event: UIEvent) => void) {}

  send(event: UIEvent): void {
    this.callback(event);
  }
}
