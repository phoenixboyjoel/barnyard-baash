# Barnyard Baash matchmaker

A tiny Cloudflare Worker that introduces players for online play by barn code
(WebRTC signaling). A host asks for a 5-digit code; friends join with it; the
Worker passes WebRTC offers, answers and ICE candidates between them. After
that the players talk directly, or through a TURN relay when their routers
won't allow a direct connection. Gameplay never goes through the Worker.

The game's side is `src/net/rtc_link.gd`; its address is `Net.SIGNAL_URL` in
`src/autoload/net.gd`.

## Run it locally

```
cd tools/signal
npm install
npm run dev
```

It listens on `ws://127.0.0.1:8787/ws`. Point the game at it with
`--signal=ws://127.0.0.1:8787/ws` (see `tools/net_pair.sh`, `NET_MODE=code`).

## Deploy (free tier)

1. A Cloudflare account (free).
2. `npx wrangler login` (opens a browser to sign in).
3. `npm run deploy`. It prints the address, like
   `https://barnyard-baash-signal.<your-subdomain>.workers.dev`.
4. Put `wss://barnyard-baash-signal.<your-subdomain>.workers.dev/ws` into
   `SIGNAL_URL` in `src/autoload/net.gd` and rebuild the game.

Free-tier limits (Cloudflare, 2026): 100,000 Worker requests and 100,000
Durable Object requests a day. A barn uses a few dozen messages to connect
players, and idle sockets hibernate, so a playtest group won't come close.

## TURN relay (when a friend can't connect)

About one home network in five won't let two players connect directly. A
TURN relay fixes that. Cloudflare's is free up to 1,000 GB a month.

1. Cloudflare dashboard > Realtime > TURN Server > create a key.
2. `npx wrangler secret put TURN_KEY_ID` (paste the key id).
3. `npx wrangler secret put TURN_KEY_TOKEN` (paste the API token).

No redeploy needed. The Worker then hands out short-lived TURN credentials
with every barn; without the secrets it hands out public STUN servers only.
