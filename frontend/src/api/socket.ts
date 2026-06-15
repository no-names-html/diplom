type Handler = (msg: Record<string, unknown>) => void

class SocketClient {
  private ws: WebSocket | null = null
  private handlers = new Map<string, Handler[]>()
  private reconnectDelay = 3000

  connect() {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    this.ws = new WebSocket(`${proto}://${location.host}/ws/frontend`)

    this.ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data as string) as Record<string, unknown>
        const type = msg.type as string
        this.handlers.get(type)?.forEach(h => h(msg))
      } catch { /* ignore malformed messages */ }
    }

    this.ws.onclose = () => {
      setTimeout(() => this.connect(), this.reconnectDelay)
    }
  }

  on(type: string, handler: Handler) {
    if (!this.handlers.has(type)) this.handlers.set(type, [])
    this.handlers.get(type)!.push(handler)
  }

  send(data: object) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
    }
  }
}

export const socket = new SocketClient()
