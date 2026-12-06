const $ = (id) => document.getElementById(id);
const state = { text: "", category: null, severity: null, lat: null, lon: null, area: "", map: null, layer: null };
const LABEL = { hospital: "Hospitals", police: "Police stations", fire: "Fire stations", pharmacy: "Pharmacies" };

function show(id) { ["s1", "s2", "s3"].forEach((s) => ($(s).hidden = s !== id)); window.scrollTo(0, 0); }
function el(tag, text, cls) { const e = document.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; }

/* ---------- Step 1: AI classification ---------- */
$("analyse").onclick = async () => {
  const text = $("situation").value.trim();
  if (!text) { $("situation").focus(); return; }
  state.text = text;
  $("analyse").disabled = true;
  try {
    const r = await fetch("/api/classify", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
    const d = await r.json();
    state.category = d.category; state.severity = d.severity;
    const box = $("aiBox"); box.hidden = false; box.replaceChildren();
    box.className = "panel" + (d.severity === "critical" ? " critical" : "");
    box.append(el("strong", `Detected: ${LABEL[d.category]} (${Math.round(d.confidence * 100)}% sure, ${d.severity} priority)`));
    if (d.severity === "critical") box.append(el("p", "Call 112 or 108 now, then follow the steps below."));
    const ul = el("ul"); d.tips.forEach((t) => ul.append(el("li", t))); box.append(ul);
    const go = el("button", "Continue with " + LABEL[d.category], "primary"); go.onclick = startLocation; box.append(go);
    if (d.confidence < 0.45) box.append(el("p", "Not very sure. You can pick a category below instead.", "muted"));
  } finally { $("analyse").disabled = false; }
};

document.querySelectorAll(".chip").forEach((b) => (b.onclick = () => {
  state.category = b.dataset.cat; state.severity = "normal"; state.text = state.text || "(selected manually)"; startLocation();
}));

/* ---------- Voice input ---------- */
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
if (!SR) { $("mic").disabled = true; $("mic").title = "Voice input needs Chrome or Edge"; }
$("mic").onclick = () => {
  const rec = new SR(); rec.lang = $("lang").value; rec.interimResults = false;
  $("mic").textContent = "Listening...";
  rec.onresult = (e) => { $("situation").value = e.results[0][0].transcript; };
  rec.onend = () => { $("mic").textContent = "Speak"; if ($("situation").value) $("analyse").click(); };
  rec.onerror = () => { $("mic").textContent = "Speak"; };
  rec.start();
};

/* ---------- Steps 2 and 3: GPS + verification ---------- */
function startLocation() { show("s2"); detect(); }
$("retryLoc").onclick = detect;

function detect() {
  $("addr").textContent = "Detecting your location..."; $("confirmLoc").disabled = true;
  if (!navigator.geolocation) { $("addr").textContent = "Location is not supported. Enter it manually below."; return; }
  navigator.geolocation.getCurrentPosition(async (p) => {
    state.lat = p.coords.latitude; state.lon = p.coords.longitude;
    $("addr").textContent = `Found coordinates ${state.lat.toFixed(5)}, ${state.lon.toFixed(5)}. Getting address...`;
    try {
      const r = await fetch(`/api/reverse?lat=${state.lat}&lon=${state.lon}`); state.area = (await r.json()).address;
    } catch { state.area = "Address unavailable"; }
    $("addr").textContent = `You are near: ${state.area} (accuracy about ${Math.round(p.coords.accuracy)} m)`;
    $("confirmLoc").disabled = false;
  }, () => { $("addr").textContent = "Location blocked. Allow location access or enter it manually below."; },
  { enableHighAccuracy: true, timeout: 12000 });
}

$("manualGo").onclick = async () => {
  const q = $("manual").value.trim(); if (!q) return;
  const r = await fetch("https://nominatim.openstreetmap.org/search?format=json&limit=1&q=" + encodeURIComponent(q));
  const d = await r.json();
  if (!d.length) { $("addr").textContent = "Place not found. Try a bigger town name."; return; }
  state.lat = +d[0].lat; state.lon = +d[0].lon; state.area = d[0].display_name;
  $("addr").textContent = `Using: ${state.area}`; $("confirmLoc").disabled = false;
};

$("confirmLoc").onclick = () => { show("s3"); search(); };
$("back").onclick = () => show("s1");
$("emerOnly").onchange = search;

/* ---------- Step 4 to 6: nearby results + map + routes ---------- */
async function search() {
  $("resTitle").textContent = `Nearest ${LABEL[state.category].toLowerCase()}`;
  $("emerOnly").parentElement.hidden = state.category !== "hospital";
  const list = $("list"); list.replaceChildren(el("li", "Searching..."));
  initMap();
  fetch("/api/log", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(state) }).catch(() => {});
  const em = $("emerOnly").checked ? 1 : 0;
  let d;
  try { d = await (await fetch(`/api/nearby?lat=${state.lat}&lon=${state.lon}&category=${state.category}&emergency=${em}`)).json(); }
  catch { list.replaceChildren(el("li", "Network error. Call 112 directly.")); return; }
  if (d.error) { list.replaceChildren(el("li", d.error + ". Call 112 directly.")); return; }
  if (!d.results.length) { list.replaceChildren(el("li", "Nothing found nearby. Call 112.")); return; }
  list.replaceChildren(); state.layer.clearLayers();
  L.marker([state.lat, state.lon]).addTo(state.layer).bindPopup("You are here");
  const pts = [[state.lat, state.lon]];
  d.results.forEach((p, i) => {
    pts.push([p.lat, p.lon]);
    L.circleMarker([p.lat, p.lon], { radius: 8, color: "#c8231e", fillOpacity: .8 }).addTo(state.layer).bindPopup(p.name);
    const li = el("li"), top = el("div", "", "top"), name = el("strong", `${i + 1}. ${p.name}`);
    if (p.emergency) name.append(el("span", "Emergency", "badge"));
    top.append(name, el("span", `${p.distance_km} km`, "dist")); li.append(top);
    if (p.hours) li.append(el("div", "Hours: " + p.hours, "muted"));
    const acts = el("div", "", "acts");
    const route = el("a", "Directions"); route.target = "_blank"; route.rel = "noopener";
    route.href = `https://www.google.com/maps/dir/?api=1&origin=${state.lat},${state.lon}&destination=${p.lat},${p.lon}&travelmode=driving`;
    acts.append(route);
    if (p.phone) { const c = el("a", "Call"); c.href = "tel:" + p.phone.replace(/[^\d+]/g, ""); acts.append(c); }
    li.append(acts); list.append(li);
  });
  state.map.fitBounds(pts.slice(0, 6), { padding: [30, 30] });
  const tips = { hospital: ["Call 108 while travelling.", "Do not move a seriously injured person unless there is danger."],
    police: ["Call 100 or 112 first.", "Stay in a public, well-lit place."], fire: ["Call 101 or 112 first.", "Leave the building and stay out."],
    pharmacy: ["Carry the old strip or prescription.", "For severe symptoms go to a hospital instead."] }[state.category];
  const t = $("tips"); t.hidden = false; t.replaceChildren(el("strong", "While you wait"));
  const ul = el("ul"); tips.forEach((x) => ul.append(el("li", x))); t.append(ul);
}

function initMap() {
  if (!state.map) {
    state.map = L.map("map");
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "&copy; OpenStreetMap contributors", maxZoom: 19 }).addTo(state.map);
    state.layer = L.layerGroup().addTo(state.map);
  }
  state.map.setView([state.lat, state.lon], 14);
  setTimeout(() => state.map.invalidateSize(), 100);
}

/* ---------- Emergency profile (localStorage only) ---------- */
const FIELDS = ["pName", "pBlood", "pMed", "c1Name", "c1Phone", "c2Name", "c2Phone"];
function profile() { try { return JSON.parse(localStorage.getItem("ef_profile")) || {}; } catch { return {}; } }
(function loadProfile() { const p = profile(); FIELDS.forEach((f) => { if (p[f]) $(f).value = p[f]; }); })();
$("saveProfile").onclick = () => {
  const p = {}; FIELDS.forEach((f) => (p[f] = $(f).value.trim()));
  try { localStorage.setItem("ef_profile", JSON.stringify(p)); $("saved").textContent = " Saved."; } catch { $("saved").textContent = " Could not save."; }
};
function phone(n) { const d = (n || "").replace(/\D/g, ""); return d.length === 10 ? "91" + d : d; }
function sosMessage() {
  const p = profile(), link = `https://www.google.com/maps?q=${state.lat},${state.lon}`;
  const bits = ["EMERGENCY - I need help."];
  if (p.pName) bits.push(`Name: ${p.pName}.`);
  if (p.pBlood) bits.push(`Blood group: ${p.pBlood}.`);
  if (p.pMed) bits.push(`Medical notes: ${p.pMed}.`);
  if (state.category) bits.push(`Need: ${LABEL[state.category]}.`);
  bits.push(`My location: ${link}`);
  return bits.join(" ");
}

/* ---------- SOS: one tap, location + medical ID to contacts ---------- */
function sosActions(host) {
  const p = profile(), msg = sosMessage(), box = el("div", "", "row");
  [["c1Name", "c1Phone"], ["c2Name", "c2Phone"]].forEach(([n, ph]) => {
    if (!phone(p[ph])) return;
    const w = el("a", `WhatsApp ${p[n] || "contact"}`, "call"); w.href = `https://wa.me/${phone(p[ph])}?text=${encodeURIComponent(msg)}`; w.target = "_blank"; w.rel = "noopener";
    const m = el("a", "SMS", "call"); m.href = `sms:+${phone(p[ph])}?body=${encodeURIComponent(msg)}`;
    box.append(w, m);
  });
  if (!box.children.length) host.append(el("p", "No contacts saved yet. Add them in My emergency profile.", "muted"));
  const sh = el("button", "Share to any app", "ghost"); sh.type = "button";
  sh.onclick = () => (navigator.share ? navigator.share({ text: msg }).catch(() => {}) : window.open("https://wa.me/?text=" + encodeURIComponent(msg), "_blank", "noopener"));
  const c = el("a", "Call 112 now", "call all"); c.href = "tel:112";
  box.append(sh, c); host.append(box);
}

$("quickSos").onclick = () => {
  const panel = $("sosPanel"); panel.hidden = false; panel.replaceChildren(el("strong", "Getting your location..."));
  if (!navigator.geolocation) { panel.replaceChildren(el("strong", "Location not supported. Call 112 now.")); return; }
  navigator.geolocation.getCurrentPosition((pos) => {
    state.lat = pos.coords.latitude; state.lon = pos.coords.longitude;
    panel.replaceChildren(el("strong", `Location ready (accuracy about ${Math.round(pos.coords.accuracy)} m). Send it now:`));
    sosActions(panel);
    fetch("/api/log", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: "QUICK SOS", category: "sos", severity: "critical", lat: state.lat, lon: state.lon }) }).catch(() => {});
  }, () => panel.replaceChildren(el("strong", "Location blocked. Allow location access or call 112 now.")), { enableHighAccuracy: true, timeout: 10000 });
};

/* Step-3 SOS button uses the same message */
$("sos").onclick = () => { const h = $("tips"); h.hidden = false; h.replaceChildren(el("strong", "Send your location:")); sosActions(h); };
