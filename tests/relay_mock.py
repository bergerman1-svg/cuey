"""A local stand-in for the meeting point (Supabase Realtime broadcast), for the remote and screen-share tests.
It speaks the same few messages as the real one, and like the real one it stores nothing: who is not listening misses the message.
A stand-in can never tell that the real service changed (ntfy.sh, 17.12.2026: the remote was dead for 12 days while these tests were green).
The real one is checked every day and before every release by tests/live_connect.py"""
import json, re

class Relay:
    def __init__(self): self.subs = {}; self.posts = []; self.refuse = False; self.sockets = 0
    async def attach(self, ctx):
        await ctx.route_web_socket(re.compile(r'wss://[a-z]+\.supabase\.co/realtime/v1/websocket.*'), self._ws)
        # a page closing its socket without a close code trips Playwright's websocket stand-in (KeyError 'code'): always close with 1000
        await ctx.add_init_script("(()=>{const c=WebSocket.prototype.close;WebSocket.prototype.close=function(code,reason){return c.call(this,code||1000,reason||'')}})()")
    def _ws(self, ws):
        self.sockets += 1
        def got(raw):
            m = json.loads(raw); T, ev = m['topic'], m['event']
            if T == 'phoenix': return self._to(ws, {'topic': T, 'event': 'phx_reply', 'payload': {'status': 'ok', 'response': {}}, 'ref': m['ref']})
            if ev == 'phx_join':
                if self.refuse: return self._to(ws, {'topic': T, 'event': 'phx_reply', 'payload': {'status': 'error', 'response': {'reason': 'refused'}}, 'ref': m['ref']})
                self.subs.setdefault(T, []).append(ws); return self._to(ws, {'topic': T, 'event': 'phx_reply', 'payload': {'status': 'ok', 'response': {}}, 'ref': m['ref']})
            if ev == 'broadcast' and ws in self.subs.get(T, []):
                self.posts.append((T[9:], m['payload']['payload'])); self._out(T, m['payload'], ws)
        ws.on_message(got)
    def _to(self, ws, o):
        try: ws.send(json.dumps(o))
        except Exception: pass
    def _out(self, T, payload, but=None):
        for w in list(self.subs.get(T, [])):
            if w is not but: self._to(w, {'topic': T, 'event': 'broadcast', 'payload': payload, 'ref': None})
    def post(self, name, msg): self._out('realtime:' + name, {'type': 'broadcast', 'event': 'm', 'payload': msg})
    def cut(self, name=None):  # the line drops: the server says so and forgets who was listening
        for T in ([('realtime:' + name)] if name else list(self.subs)):
            for w in self.subs.pop(T, []): self._to(w, {'topic': T, 'event': 'phx_close', 'payload': {}, 'ref': None})
