// Browser/Node port of approval_queue.py. tests/test_queue_parity.py checks the hashes and decisions match Python.
(function (root) {
  const K = new Uint32Array([0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2]);
  function sha256(str) {
    const b = new TextEncoder().encode(str), l = b.length, n = (((l + 8) >> 6) + 1) << 6, m = new Uint8Array(n);
    m.set(b); m[l] = 0x80;
    const dv = new DataView(m.buffer); dv.setUint32(n - 4, (l * 8) >>> 0); dv.setUint32(n - 8, Math.floor(l * 8 / 4294967296));
    let h = new Uint32Array([0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]);
    const w = new Uint32Array(64), rr = (x, k) => (x >>> k) | (x << (32 - k));
    for (let o = 0; o < n; o += 64) {
      for (let i = 0; i < 16; i++) w[i] = dv.getUint32(o + i * 4);
      for (let i = 16; i < 64; i++) { const a = rr(w[i-15],7)^rr(w[i-15],18)^(w[i-15]>>>3), c = rr(w[i-2],17)^rr(w[i-2],19)^(w[i-2]>>>10); w[i] = (w[i-16] + a + w[i-7] + c) >>> 0; }
      let [a,b2,c,d,e,f,g,hh] = h;
      for (let i = 0; i < 64; i++) {
        const t1 = (hh + (rr(e,6)^rr(e,11)^rr(e,25)) + ((e&f)^(~e&g)) + K[i] + w[i]) >>> 0, t2 = ((rr(a,2)^rr(a,13)^rr(a,22)) + ((a&b2)^(a&c)^(b2&c))) >>> 0;
        hh = g; g = f; f = e; e = (d + t1) >>> 0; d = c; c = b2; b2 = a; a = (t1 + t2) >>> 0;
      }
      h = h.map((v, i) => (v + [a,b2,c,d,e,f,g,hh][i]) >>> 0);
    }
    return [...h].map((v) => v.toString(16).padStart(8, "0")).join("");
  }
  const GENESIS = "0".repeat(64);
  const entryHash = (n, actor, action, item, detail, prev) => sha256(`${n}|${actor}|${action}|${item}|${detail}|${prev}`);
  const E = (typeof require !== "undefined" && typeof module !== "undefined") ? require("./engine.js") : root.Engine;

  class Queue {
    constructor() { this.items = {}; this.log = []; }
    _log(actor, action, item, detail = "") {
      const n = this.log.length, prev = n ? this.log[n - 1].hash : GENESIS;
      const e = { n, actor, action, item, detail, prev, hash: entryHash(n, actor, action, item, detail, prev) };
      this.log.push(e); return e;
    }
    add(pb, msg, row, actor = "sweep") {
      const it = { id: msg.id, from: msg.from, text: msg.text, label: row.label, draft: row.draft, flags: [...(row.flags || [])], pb, status: row.draft ? "pending" : "needs_edit" };
      if (row.label === "ignore") it.status = "no action";
      this.items[it.id] = it; this._log(actor, "queued", it.id, `${it.label}; ${it.status}`); return it;
    }
    _open(actor, action, iid) {
      const it = this.items[iid];
      if (!it) { this._log(actor, action + " refused", iid, "unknown item"); return [null, "unknown item"]; }
      if (!["pending", "needs_edit"].includes(it.status)) { this._log(actor, action + " refused", iid, "already " + it.status); return [null, "already " + it.status]; }
      return [it, null];
    }
    approve(iid, actor, note = "") {
      const [it, err] = this._open(actor, "approve", iid); if (err) return [false, err];
      if (!actor) { this._log("?", "approve refused", iid, "no reviewer name"); return [false, "reviewer name required"]; }
      if (it.status === "needs_edit" || !it.draft) { this._log(actor, "approve refused", iid, "no safe draft, edit first"); return [false, "no safe draft, edit first"]; }
      if (it.flags.some((f) => f.startsWith("suspicious")) && !note.trim()) { this._log(actor, "approve refused", iid, "suspicious message needs a written note"); return [false, "suspicious message needs a written note"]; }
      it.status = "approved (not sent)"; this._log(actor, "approved", iid, note.trim()); return [true, ""];
    }
    edit(iid, actor, nd) {
      const [it, err] = this._open(actor, "edit", iid); if (err) return [false, err];
      const issues = E.checkDraft(it.pb, nd).concat(E.violations(it.pb, nd));
      if (issues.length) { this._log(actor, "edit refused", iid, issues.join(", ")); return [false, issues.join(", ")]; }
      it.draft = nd; it.status = "pending"; this._log(actor, "edited", iid, "draft replaced, guards passed"); return [true, ""];
    }
    reject(iid, actor, reason) {
      const [it, err] = this._open(actor, "reject", iid); if (err) return [false, err];
      if (!(reason || "").trim()) { this._log(actor, "reject refused", iid, "reason required"); return [false, "reason required"]; }
      it.status = "rejected"; this._log(actor, "rejected", iid, reason.trim()); return [true, ""];
    }
  }
  function verifyLog(log) {
    let prev = GENESIS;
    for (let i = 0; i < log.length; i++) {
      const e = log[i];
      if (e.n !== i || e.prev !== prev || e.hash !== entryHash(e.n, e.actor, e.action, e.item, e.detail, e.prev)) return [false, i];
      prev = e.hash;
    }
    return [true, null];
  }
  const api = { Queue, verifyLog, sha256, GENESIS };
  if (typeof module !== "undefined") module.exports = api; else root.QueueLib = api;
})(this);
