import type { WebSocketEvent } from '../types';

type Listener = (event: WebSocketEvent) => void;

class WebSocketClient {
  private socket: WebSocket | null = null;
  private listeners: Listener[] = [];
  private isConnected: boolean = false;
  private reconnectInterval: number = 3000;

  connect() {
    if (this.socket && (this.socket.readyState === WebSocket.OPEN || this.socket.readyState === WebSocket.CONNECTING)) {
      return;
    }

    try {
      this.socket = new WebSocket('ws://localhost:8000/ws');

      this.socket.onopen = () => {
        console.log('[WebSocket Client] Connected to FlowCare WS Server');
        this.isConnected = true;
      };

      this.socket.onmessage = (event) => {
        try {
          const data: WebSocketEvent = JSON.parse(event.data);
          this.notifyListeners(data);
        } catch (err) {
          console.error('[WebSocket Client] Failed to parse message:', err);
        }
      };

      this.socket.onclose = () => {
        console.warn('[WebSocket Client] Closed. Attempting reconnect in 3s...');
        this.isConnected = false;
        setTimeout(() => this.connect(), this.reconnectInterval);
      };

      this.socket.onerror = (err) => {
        console.error('[WebSocket Client] Error:', err);
        this.socket?.close();
      };
    } catch (e) {
      console.error('[WebSocket Client] Failed connection:', e);
      setTimeout(() => this.connect(), this.reconnectInterval);
    }
  }

  subscribe(listener: Listener) {
    this.listeners.push(listener);
    return () => {
      this.listeners = this.listeners.filter(l => l !== listener);
    };
  }

  private notifyListeners(event: WebSocketEvent) {
    this.listeners.forEach(l => l(event));
  }

  getStatus(): boolean {
    return this.isConnected;
  }
}

export const wsClient = new WebSocketClient();
