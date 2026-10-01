// Barnyard Baash matchmaker (WebRTC signaling) on Cloudflare Workers.
//
// It only introduces players: a host asks for a barn code, friends join with
// it, and the server passes WebRTC offers, answers and ICE candidates between
// them. Gameplay never goes through here (players connect to each other, or
// through a TURN relay when their routers won't allow that).
//
// One Durable Object ("all") holds every lobby; sockets use the hibernation
// API, so idle barns cost nothing. Each socket remembers {code, id}: the host
// is id 1, friends 2..9.
//
// Messages (JSON text):
//   -> {t:"host"}                     <- {t:"joined", code, id:1, ice}
//   -> {t:"join", code}               <- {t:"joined", code, id, ice} | {t:"error", msg}
//                                     host gets {t:"peer", id}
//   -> {t:"offer"|"answer"|"cand", to, ...}   forwarded with from:id
//   friend leaves: host gets {t:"gone", id}; host leaves: friends get {t:"closed"}
//   "ping" (plain text) -> "pong" without waking the object.
//
// ICE servers: public STUN always; Cloudflare Realtime TURN when the secrets
// TURN_KEY_ID and TURN_KEY_TOKEN are set (wrangler secret put ...).

const MAX_PEERS = 9;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/ws") {
      if (request.headers.get("Upgrade") !== "websocket") {
        return new Response("Expected a WebSocket", { status: 426 });
      }
      const stub = env.LOBBIES.get(env.LOBBIES.idFromName("all"));
      return stub.fetch(request);
    }
    return new Response("Barnyard Baash matchmaker. Nothing to see here.", {
      headers: { "content-type": "text/plain" },
    });
  },
};

export class Lobbies {
  constructor(ctx, env) {
    this.ctx = ctx;
    this.env = env;
    this.ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair("ping", "pong"));
  }

  async fetch(_request) {
    const pair = new WebSocketPair();
    const [client, server] = Object.values(pair);
    this.ctx.acceptWebSocket(server);
    server.serializeAttachment({ code: "", id: 0 });
    return new Response(null, { status: 101, webSocket: client });
  }

  sockets(code) {
    return this.ctx.getWebSockets().filter((ws) => {
      const a = ws.deserializeAttachment() || {};
      return a.code === code;
    });
  }

  find(code, id) {
    return this.sockets(code).find((ws) => (ws.deserializeAttachment() || {}).id === id);
  }

  send(ws, msg) {
    try {
      ws.send(JSON.stringify(msg));
    } catch (_e) {
      // the socket is already closing; its close handler cleans up
    }
  }

  newCode() {
    for (let i = 0; i < 50; i++) {
      const code = String(Math.floor(10000 + Math.random() * 90000));
      if (this.sockets(code).length === 0) return code;
    }
    return "";
  }

  async ice() {
    const servers = [{ urls: ["stun:stun.cloudflare.com:3478", "stun:stun.l.google.com:19302"] }];
    const id = this.env.TURN_KEY_ID;
    const token = this.env.TURN_KEY_TOKEN;
    if (!id || !token) return servers;
    try {
      const r = await fetch(`https://rtc.live.cloudflare.com/v1/turn/keys/${id}/credentials/generate-ice-servers`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ ttl: 86400 }),
      });
      if (!r.ok) return servers;
      const j = await r.json();
      const extra = Array.isArray(j.iceServers) ? j.iceServers : j.iceServers ? [j.iceServers] : [];
      return servers.concat(extra);
    } catch (_e) {
      return servers;
    }
  }

  async webSocketMessage(ws, data) {
    let msg;
    try {
      msg = JSON.parse(typeof data === "string" ? data : new TextDecoder().decode(data));
    } catch (_e) {
      return;
    }
    const me = ws.deserializeAttachment() || { code: "", id: 0 };
    switch (msg.t) {
      case "host": {
        const code = this.newCode();
        if (!code) return this.send(ws, { t: "error", msg: "No free barn codes. Try again." });
        ws.serializeAttachment({ code, id: 1 });
        return this.send(ws, { t: "joined", code, id: 1, ice: await this.ice() });
      }
      case "join": {
        const code = String(msg.code || "").trim();
        const host = this.find(code, 1);
        if (!host) return this.send(ws, { t: "error", msg: "No barn with that code." });
        const used = new Set(this.sockets(code).map((s) => (s.deserializeAttachment() || {}).id));
        let id = 0;
        for (let i = 2; i <= MAX_PEERS; i++) {
          if (!used.has(i)) {
            id = i;
            break;
          }
        }
        if (!id) return this.send(ws, { t: "error", msg: "That barn is full." });
        ws.serializeAttachment({ code, id });
        this.send(ws, { t: "joined", code, id, ice: await this.ice() });
        return this.send(host, { t: "peer", id });
      }
      case "offer":
      case "answer":
      case "cand": {
        if (!me.code) return;
        const to = this.find(me.code, Number(msg.to));
        if (to) this.send(to, { ...msg, from: me.id });
        return;
      }
    }
  }

  async webSocketClose(ws, _code, _reason, _clean) {
    this.leave(ws);
  }

  async webSocketError(ws, _err) {
    this.leave(ws);
  }

  leave(ws) {
    const me = ws.deserializeAttachment() || {};
    if (!me.code) return;
    ws.serializeAttachment({ code: "", id: 0 });
    for (const other of this.sockets(me.code)) {
      if (other === ws) continue;
      if (me.id === 1) {
        this.send(other, { t: "closed" });
        other.serializeAttachment({ code: "", id: 0 });
      } else if ((other.deserializeAttachment() || {}).id === 1) {
        this.send(other, { t: "gone", id: me.id });
      }
    }
  }
}
