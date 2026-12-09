if (!Auth.token) location.href = "login.html";
let opts, hist = [];
const cname = (c) => (L === "en" ? c[0].toUpperCase() + c.slice(1) : (CROPNAMES[c] || {})[L] || c);
const money = (n) => "₹" + Number(n).toLocaleString("en-IN");

function logout() { Auth.clear(); location.href = "login.html"; }
function fail(e) { if (e.status === 401) return logout(); $("err").textContent = e.message; }

function fillCrops() {
  const cur = $("crop").value;
  $("crop").innerHTML = opts.crops.map((c) => `<option value="${c}">${cname(c)}</option>`).join("");
  $("crop").value = cur || opts.crops[0];
}
function renderHistory() {
  const t = T();
  $("hist").innerHTML = hist.length ? hist.map((h, i) =>
    `<li data-i="${i}" tabindex="0"><span>${cname(h.crop)} · ${h.qty}q · ${h.location}</span><strong>${h.best} ${money(h.net)}</strong></li>`).join("")
    : `<li style="cursor:default">${t.norecent}</li>`;
}
function onLang() {
  $("hello").textContent = `${T().hello}, ${Auth.user.name}`;
  fillCrops(); renderHistory(); $("out").innerHTML = "";
}
function spark(h) {
  const mn = Math.min(...h), mx = Math.max(...h), w = 300, ht = 36;
  const p = h.map((v, i) => `${((i / (h.length - 1)) * w).toFixed(1)},${(ht - 2 - ((v - mn) / (mx - mn || 1)) * (ht - 4)).toFixed(1)}`).join(" ");
  return `<svg viewBox="0 0 ${w} ${ht}" preserveAspectRatio="none" role="img" aria-label="14-day price trend"><polyline points="${p}" fill="none" stroke="currentColor" stroke-width="2.5"/></svg>`;
}

async function run(e) {
  if (e) e.preventDefault();
  $("err").textContent = ""; const t = T();
  const q = new URLSearchParams({ crop: $("crop").value, qty: $("qty").value, location: $("loc").value, rate: $("rate").value, fee: $("fee").value });
  try {
    const d = await api("/api/advice?" + q), best = d.results[0];
    $("out").innerHTML = `<div class="banner"><b>${money(best.net)}</b><div>${t.beat(d.gain_vs_nearest, d.nearest, best.mandi)}</div></div>` +
      d.results.slice(0, 6).map((m, i) => `<div class="card ${i ? "" : "best"}"><div class="top"><strong>${m.mandi}${i ? "" : " · " + t.best}</strong><span class="net">${money(m.net)}</span></div>
      <div class="meta">₹${m.price}/q · ${m.km} ${t.km} · −${money(m.transport)} transport · −${money(m.fee)} fee</div>
      <div><span class="tag ${m.signal}">${t[m.signal]} (${m.change_pct > 0 ? "+" : ""}${m.change_pct}%)</span></div>${spark(m.history)}</div>`).join("");
    hist = await api("/api/history"); renderHistory();
  } catch (er) { fail(er); }
}

$("f").addEventListener("submit", run);
$("logout").onclick = logout;
$("hist").onclick = (e) => {
  const li = e.target.closest("li[data-i]"); if (!li) return;
  const h = hist[li.dataset.i]; $("crop").value = h.crop; $("qty").value = h.qty; $("loc").value = h.location; run();
};
$("mic").onclick = () => {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) return alert("Voice input not supported in this browser (try Chrome).");
  const r = new SR(); r.lang = { en: "en-IN", te: "te-IN", hi: "hi-IN" }[L];
  r.onresult = (ev) => {
    const s = ev.results[0][0].transcript.toLowerCase();
    const hit = opts.crops.find((c) => s.includes(c) || Object.values(CROPNAMES[c] || {}).some((n) => s.includes(n)));
    if (hit) { $("crop").value = hit; run(); } else alert("Heard: " + s);
  }; r.start();
};

(async () => {
  try {
    const me = await api("/api/me"); Auth.set(Auth.token, me);
    [opts, hist] = [await api("/api/options"), await api("/api/history")];
    $("loc").innerHTML = opts.locations.map((l) => `<option>${l}</option>`).join("");
    $("loc").value = opts.locations.includes(me.district) ? me.district : "Medchal";
    initLang(); onLang();
  } catch (e) { fail(e); }
})();
