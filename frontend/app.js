// SewSmart v1.0 web client (plain JavaScript, hash routing).
const app = document.getElementById("app");
const nav = document.getElementById("nav");

const session = {
  get token() { return localStorage.getItem("ss_token"); },
  get role() { return localStorage.getItem("ss_role"); },
  get name() { return localStorage.getItem("ss_name"); },
  get refresh() { return localStorage.getItem("ss_refresh"); },
  save(d) { localStorage.setItem("ss_token", d.access_token); localStorage.setItem("ss_refresh", d.refresh_token); localStorage.setItem("ss_role", d.role); localStorage.setItem("ss_name", d.name); },
  clear() { ["ss_token", "ss_refresh", "ss_role", "ss_name"].forEach(k => localStorage.removeItem(k)); },
};

// SS-11: try one silent refresh when the access token has expired.
async function tryRefresh() {
  if (!session.refresh) return false;
  const res = await fetch("/api/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: session.refresh }) });
  if (!res.ok) return false;
  session.save(await res.json());
  return true;
}

async function api(path, opts = {}, retried = false) {
  const headers = { ...(opts.headers || {}) };
  if (session.token) headers["Authorization"] = "Bearer " + session.token;
  if (opts.json !== undefined) { headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(opts.json); }
  const res = await fetch(path, { ...opts, headers });
  if (res.status === 401 && session.token) {
    if (!retried && await tryRefresh()) return api(path, opts, true);
    session.clear(); location.hash = "#/login"; throw new Error("Session expired — please log in again");
  }
  const data = res.headers.get("content-type")?.includes("json") ? await res.json() : null;
  if (!res.ok) {
    let msg = data?.detail || "Something went wrong";
    if (Array.isArray(msg)) msg = msg.map(e => `${e.loc.at(-1)}: ${e.msg}`).join("; ");
    throw new Error(msg);
  }
  return data;
}

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const stars = r => "★".repeat(Math.round(r)) + "☆".repeat(5 - Math.round(r));
function toast(msg) { const t = document.getElementById("toast"); t.textContent = msg; t.classList.remove("hidden"); setTimeout(() => t.classList.add("hidden"), 2500); }

function renderNav() {
  const r = location.hash;
  const link = (h, t) => `<a href="${h}" class="${r.startsWith(h) ? "active" : ""}">${t}</a>`;
  if (!session.token) { nav.innerHTML = link("#/login", "Log in") + link("#/register", "Register"); return; }
  nav.innerHTML = (session.role === "customer"
    ? link("#/tailors", "Find tailors") + link("#/designs", "My designs") + link("#/orders", "My orders")
    : link("#/orders", "Incoming orders") + link("#/profile", "My profile"))
    + link("#/chats", "Messages") + `<button id="logout">Log out (${esc(session.name)})</button>`;
  document.getElementById("logout").onclick = async () => { try { await api("/api/auth/logout", { method: "POST" }); } catch (e) {} session.clear(); location.hash = "#/login"; };
}

// ---------- SS-1 Register ----------
function viewRegister() {
  app.innerHTML = `<div class="card auth"><h1>Create your account</h1><p class="sub">Join SewSmart as a customer or a tailor.</p>
    <form id="f"><label>Full name</label><input name="name" required>
    <label>Email</label><input name="email" type="email" required>
    <label>Password (at least 8 characters)</label><input name="password" type="password" required>
    <label>I am a</label><select name="role"><option value="customer">Customer</option><option value="tailor">Tailor</option></select>
    <div class="err" id="err"></div><button class="btn">Register</button></form>
    <p class="meta">Already registered? <a href="#/login">Log in</a></p></div>`;
  document.getElementById("f").onsubmit = async e => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(e.target));
    if (d.password.length < 8) { document.getElementById("err").textContent = "Password must be at least 8 characters"; return; }
    try { await api("/api/auth/register", { method: "POST", json: d }); toast("Account created. Please log in."); location.hash = "#/login"; }
    catch (err) { document.getElementById("err").textContent = err.message; }
  };
}

// ---------- SS-2 Log in ----------
function viewLogin() {
  app.innerHTML = `<div class="card auth"><h1>Welcome back</h1><p class="sub">Log in to SewSmart.</p>
    <form id="f"><label>Email</label><input name="email" type="email" required>
    <label>Password</label><input name="password" type="password" required>
    <div class="err" id="err"></div><button class="btn">Log in</button></form>
    <p class="meta">New here? <a href="#/register">Create an account</a></p></div>`;
  document.getElementById("f").onsubmit = async e => {
    e.preventDefault();
    try { const d = await api("/api/auth/login", { method: "POST", json: Object.fromEntries(new FormData(e.target)) }); session.save(d); location.hash = d.role === "customer" ? "#/tailors" : "#/orders"; }
    catch (err) { document.getElementById("err").textContent = err.message; }
  };
}

// ---------- SS-3 Browse and filter tailors ----------
function tailorCard(t) {
  return `<div class="card tailor" data-id="${t.id}"><h3>${esc(t.name)}</h3>
    <div class="meta">${esc(t.city)} · ${t.experience_years} years experience</div>
    <div class="chips">${t.categories.map(c => `<span>${esc(c)}</span>`).join("")}</div>
    <div class="price">From Rs ${t.starting_price.toLocaleString()}</div>
    <div class="meta"><span class="stars">${stars(t.rating)}</span> ${t.rating || "No ratings"} ${t.review_count ? `(${t.review_count})` : ""}</div></div>`;
}

async function viewTailors() {
  app.innerHTML = `<h1>Find a tailor</h1><p class="sub">Browse tailors and filter by keyword, price and city.</p>
    <form class="card filters" id="f"><div><label>Keyword</label><input name="q" placeholder="e.g. bridal, kurta"></div>
    <div><label>City</label><input name="city" placeholder="Lahore"></div>
    <div><label>Min price (Rs)</label><input name="min_price" type="number" min="0"></div>
    <div><label>Max price (Rs)</label><input name="max_price" type="number" min="0"></div>
    <button class="btn">Search</button></form>
    <div class="card rec" id="rec"><div class="rec-head"><h3>✨ Recommended for you</h3><span class="meta">AI match based on your search, budget and past orders</span></div>
      <div class="rec-form"><input id="rq" placeholder="Describe what you need, e.g. bridal lehenga with embroidery"><input id="rbudget" type="number" min="0" placeholder="Budget (Rs)"><button class="btn small" id="rgo">Recommend</button></div>
      <div id="reclist" class="grid"></div></div>
    <h3>All tailors</h3><div id="list" class="grid"></div>`;
  const load = async () => {
    const params = new URLSearchParams([...new FormData(document.getElementById("f"))].filter(([, v]) => v));
    const list = await api("/api/tailors?" + params);
    const box = document.getElementById("list");
    box.innerHTML = list.length ? list.map(tailorCard).join("") : `<div class="empty">No tailors found</div>`;
    box.querySelectorAll(".tailor").forEach(c => c.onclick = () => location.hash = "#/tailor/" + c.dataset.id);
  };
  document.getElementById("f").onsubmit = e => { e.preventDefault(); load(); };
  load();
  // SS-12: AI recommendations (falls back to the normal list if empty)
  const loadRec = async () => {
    const p = new URLSearchParams();
    const q = document.getElementById("rq").value.trim(), b = document.getElementById("rbudget").value;
    if (q) p.set("q", q); if (b) p.set("budget", b);
    let recs = [];
    try { recs = await api("/api/tailors/recommended?" + p); } catch (e) { recs = []; }
    const box = document.getElementById("reclist");
    if (!recs.length) { document.getElementById("rec").classList.add("hidden"); return; }
    document.getElementById("rec").classList.remove("hidden");
    box.innerHTML = recs.map(t => tailorCard(t).replace('<h3>', `<div class="match">${t.match}% match</div><h3>`).replace(/<\/div>$/, `<div class="why">${esc(t.reason)}</div></div>`)).join("");
    box.querySelectorAll(".tailor").forEach(c => c.onclick = () => location.hash = "#/tailor/" + c.dataset.id);
  };
  document.getElementById("rgo").onclick = loadRec;
  loadRec();
}

// ---------- SS-4 Tailor profile and portfolio ----------
async function viewTailor(id) {
  const t = await api("/api/tailors/" + id);
  app.innerHTML = `<div class="card"><div class="row"><div class="col"><h1>${esc(t.name)}</h1>
      <div class="meta">${esc(t.city)} · ${t.experience_years} years experience</div>
      <div class="chips">${t.categories.map(c => `<span>${esc(c)}</span>`).join("")}</div>
      <p>${esc(t.bio)}</p><div><span class="stars">${stars(t.rating)}</span> ${t.rating || "No ratings yet"} ${t.review_count ? `(${t.review_count} reviews)` : ""}</div></div>
      <div>${session.role === "customer" ? `<a class="btn" href="#/order/new/${t.id}">Place order</a> <a class="btn secondary" href="#/chat/${t.user_id}">Chat</a>` : ""}</div></div></div>
    <div class="row"><div class="col card"><h3>Garment prices</h3><table><tr><th>Garment</th><th>Price</th></tr>
      ${t.prices.map(p => `<tr><td>${esc(p.garment_type)}</td><td>Rs ${p.price.toLocaleString()}</td></tr>`).join("")}</table></div>
    <div class="col card"><h3>Portfolio</h3><div class="portfolio">${t.portfolio.map(p => `<img src="${esc(p.image_url)}" alt="${esc(p.title)}" title="${esc(p.title)}">`).join("") || "<p class='meta'>No samples yet</p>"}</div></div></div>
    <div class="card"><h3>Reviews</h3>${t.reviews.map(r => `<p><span class="stars">${stars(r.rating)}</span> ${esc(r.comment)} <span class="meta">— ${r.date}</span></p>`).join("") || "<p class='meta'>No reviews yet</p>"}</div>`;
  app.querySelectorAll(".portfolio img").forEach(img => img.onclick = () => {
    const lb = document.createElement("div"); lb.className = "lightbox"; lb.innerHTML = `<img src="${img.src}">`; lb.onclick = () => lb.remove(); document.body.appendChild(lb);
  });
}

// ---------- SS-5 Upload a design image ----------
async function viewDesigns() {
  app.innerHTML = `<h1>My designs</h1><p class="sub">Upload a picture of the design you want stitched (JPG or PNG, up to 5 MB).</p>
    <div class="card"><input type="file" id="file" accept="image/jpeg,image/png"><div class="preview" id="pv"></div><div class="err" id="err"></div>
    <button class="btn" id="up">Upload</button></div><div class="card"><h3>Uploaded designs</h3><div class="designs" id="list"></div></div>`;
  const file = document.getElementById("file"), err = document.getElementById("err");
  file.onchange = () => {
    err.textContent = ""; const f = file.files[0]; if (!f) return;
    if (!["image/jpeg", "image/png"].includes(f.type)) { err.textContent = "Only JPG or PNG images are allowed"; file.value = ""; return; }
    if (f.size > 5 * 1024 * 1024) { err.textContent = "Image must be 5 MB or smaller"; file.value = ""; return; }
    document.getElementById("pv").innerHTML = `<img src="${URL.createObjectURL(f)}">`;
  };
  const load = async () => {
    const list = await api("/api/designs/mine");
    document.getElementById("list").innerHTML = list.map(d => `<div><img src="${d.url}"><button class="btn small secondary" data-id="${d.id}">Remove</button></div>`).join("") || "<p class='meta'>No designs yet</p>";
    document.querySelectorAll("#list button").forEach(b => b.onclick = async () => { await api("/api/designs/" + b.dataset.id, { method: "DELETE" }); load(); });
  };
  document.getElementById("up").onclick = async () => {
    if (!file.files[0]) { err.textContent = "Choose an image first"; return; }
    const fd = new FormData(); fd.append("file", file.files[0]);
    try { await api("/api/designs", { method: "POST", body: fd }); toast("Design uploaded"); file.value = ""; document.getElementById("pv").innerHTML = ""; load(); }
    catch (e) { err.textContent = e.message; }
  };
  load();
}

// ---------- SS-6 Place a stitching order ----------
const MEASURES = ["Chest", "Waist", "Hip", "Shoulder", "Sleeve", "Length"];
async function viewNewOrder(tailorId) {
  const [t, designs] = await Promise.all([api("/api/tailors/" + tailorId), api("/api/designs/mine")]);
  app.innerHTML = `<h1>Place an order</h1><p class="sub">Tailor: ${esc(t.name)}</p><form class="card" id="f">
    <label>Garment type</label><select name="garment_type" id="g">${t.prices.map(p => `<option value="${esc(p.garment_type)}" data-price="${p.price}">${esc(p.garment_type)}</option>`).join("")}</select>
    <div class="price" id="price"></div>
    <label>Design (optional)</label><select name="design_id"><option value="">No design</option>${designs.map(d => `<option value="${d.id}">${esc(d.filename)}</option>`).join("")}</select>
    <label>Measurements (inches)</label><div class="measure">${MEASURES.map(m => `<div><label>${m}</label><input name="m_${m}" type="number" step="0.5" min="1" required></div>`).join("")}</div>
    <div class="err" id="err"></div><button class="btn">Submit order</button></form>`;
  const g = document.getElementById("g");
  const showPrice = () => document.getElementById("price").textContent = "Price: Rs " + Number(g.selectedOptions[0]?.dataset.price || 0).toLocaleString();
  g.onchange = showPrice; showPrice();
  document.getElementById("f").onsubmit = async e => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(e.target));
    const measurements = {};
    for (const m of MEASURES) { const v = parseFloat(d["m_" + m]); if (!(v > 0)) { document.getElementById("err").textContent = `${m} must be a positive number`; return; } measurements[m.toLowerCase()] = v; }
    try {
      const o = await api("/api/orders", { method: "POST", json: { tailor_id: +tailorId, garment_type: d.garment_type, design_id: d.design_id ? +d.design_id : null, measurements } });
      toast("Order placed — status Pending"); location.hash = "#/order/" + o.id;
    } catch (err) { document.getElementById("err").textContent = err.message; }
  };
}

// ---------- SS-7 / SS-8 Orders, status and tracking ----------
async function viewOrders() {
  const list = await api("/api/orders/mine");
  const tailor = session.role === "tailor";
  app.innerHTML = `<h1>${tailor ? "Incoming orders" : "My orders"}</h1><p class="sub">${tailor ? "Accept or reject new orders and update their progress." : "Track the status of your orders."}</p>
    <div class="card">${list.length ? `<table><tr><th>#</th><th>${tailor ? "Customer" : "Tailor"}</th><th>Garment</th><th>Price</th><th>Status</th><th>Placed</th><th></th></tr>
    ${list.map(o => `<tr><td>${o.id}</td><td>${esc(tailor ? o.customer.name : o.tailor.name)}</td><td>${esc(o.garment_type)}</td><td>Rs ${o.price.toLocaleString()}</td>
      <td><span class="status ${o.status}">${o.status}</span></td><td class="meta">${o.created_at}</td><td><a href="#/order/${o.id}">Open</a></td></tr>`).join("")}</table>`
    : `<div class="empty">No orders yet</div>`}</div>`;
}

const NEXT = { Accepted: "Cutting", Cutting: "Stitching", Stitching: "Ready", Ready: "Delivered" };
async function viewOrder(id) {
  const o = await api("/api/orders/" + id);
  const tailor = session.role === "tailor";
  let actions = "";
  if (tailor && o.status === "Pending") actions = `<button class="btn" data-a="accept">Accept</button> <input id="reason" placeholder="Reason (optional)" style="width:220px"> <button class="btn danger" data-a="reject">Reject</button>`;
  else if (tailor && NEXT[o.status]) actions = `<button class="btn" data-a="${NEXT[o.status]}">Mark as ${NEXT[o.status]}</button>`;
  let review = "";
  if (!tailor && o.status === "Delivered") review = `<div class="card" id="rv"><h3>Rate and review ${esc(o.tailor.name)}</h3>
      <label>Rating</label><select id="rating">${[5, 4, 3, 2, 1].map(n => `<option value="${n}">${"★".repeat(n)} (${n})</option>`).join("")}</select>
      <label>Comment</label><textarea id="comment" rows="3"></textarea><div class="err" id="rerr"></div><button class="btn" id="send">Submit review</button></div>`;
  app.innerHTML = `<h1>Order #${o.id} <span class="status ${o.status}">${o.status}</span></h1><p class="sub">${esc(o.garment_type)} · Rs ${o.price.toLocaleString()} · ${tailor ? "Customer: " + esc(o.customer.name) : "Tailor: " + esc(o.tailor.name)}</p>
    <div class="row"><div class="col card"><h3>Status timeline</h3><ul class="timeline">${o.timeline.map(h => `<li><b>${h.status}</b><div class="meta">${h.at}</div></li>`).join("")}</ul>
      ${o.reject_reason ? `<p class="meta">Reason: ${esc(o.reject_reason)}</p>` : ""}<div style="margin-top:12px">${actions}</div><div class="err" id="err"></div></div>
    <div class="col card"><h3>Measurements (inches)</h3><table>${Object.entries(o.measurements).map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join("")}</table>
      <p><a class="btn secondary small" href="#/chat/${tailor ? o.customer.id : o.tailor.user_id}">Chat with ${tailor ? "customer" : "tailor"}</a></p></div></div>${review}`;
  app.querySelectorAll("[data-a]").forEach(b => b.onclick = async () => {
    try { await api(`/api/orders/${o.id}/status`, { method: "POST", json: { action: b.dataset.a, reason: document.getElementById("reason")?.value || "" } }); viewOrder(id); }
    catch (e) { document.getElementById("err").textContent = e.message; }
  });
  const send = document.getElementById("send");
  if (send) send.onclick = async () => {
    try { const r = await api("/api/reviews", { method: "POST", json: { order_id: o.id, rating: +document.getElementById("rating").value, comment: document.getElementById("comment").value } });
      document.getElementById("rv").innerHTML = `<h3>Thank you!</h3><p>Your review is on the tailor's profile. New average rating: <b>${r.tailor_rating}</b> (${r.review_count} reviews).</p>`; }
    catch (e) { document.getElementById("rerr").textContent = e.message; }
  };
}

// ---------- SS-9 Chat ----------
async function viewChats() {
  const list = await api("/api/chat/conversations");
  app.innerHTML = `<h1>Messages</h1><div class="card">${list.map(c => `<p><a href="#/chat/${c.user_id}"><b>${esc(c.name)}</b></a> <span class="meta">— ${esc(c.last)}</span></p>`).join("") || `<div class="empty">No conversations yet</div>`}</div>`;
}

let chatTimer = null;
async function viewChat(otherId) {
  app.innerHTML = `<h1>Chat</h1><div class="card chat"><div class="msgs" id="msgs"></div><form class="send" id="f"><input name="text" placeholder="Type a message" autocomplete="off"><button class="btn">Send</button></form></div>`;
  let last = 0;
  const box = document.getElementById("msgs");
  const poll = async () => {
    const msgs = await api(`/api/chat/${otherId}?after=${last}`);
    msgs.forEach(m => { box.insertAdjacentHTML("beforeend", `<div class="msg ${m.mine ? "mine" : ""}">${esc(m.text)}<small>${m.at}</small></div>`); last = m.id; });
    if (msgs.length) box.scrollTop = box.scrollHeight;
  };
  document.getElementById("f").onsubmit = async e => {
    e.preventDefault(); const t = e.target.text.value.trim(); if (!t) return;
    await api("/api/chat", { method: "POST", json: { receiver_id: +otherId, text: t } }); e.target.reset(); poll();
  };
  await poll();
  chatTimer = setInterval(poll, 2000);
}

// ---------- Tailor profile editor ----------
async function viewProfile() {
  const t = await api("/api/tailors/me/profile");
  app.innerHTML = `<h1>My profile</h1><form class="card" id="f"><label>City</label><input name="city" value="${esc(t.city)}">
    <label>Experience (years)</label><input name="experience_years" type="number" value="${t.experience_years}">
    <label>Categories (comma separated)</label><input name="categories" value="${esc(t.categories.join(", "))}">
    <label>About</label><textarea name="bio" rows="3">${esc(t.bio)}</textarea>
    <label>Garment prices (one per line: garment = price)</label><textarea name="prices" rows="4">${t.prices.map(p => `${p.garment_type} = ${p.price}`).join("\n")}</textarea>
    <div class="err" id="err"></div><button class="btn">Save</button></form>`;
  document.getElementById("f").onsubmit = async e => {
    e.preventDefault(); const d = Object.fromEntries(new FormData(e.target)); const prices = {};
    d.prices.split("\n").map(l => l.split("=")).filter(p => p.length === 2).forEach(([g, p]) => prices[g.trim()] = parseInt(p));
    try { await api("/api/tailors/me/profile", { method: "PUT", json: { city: d.city, experience_years: +d.experience_years, bio: d.bio, categories: d.categories.split(","), prices } }); toast("Profile saved"); }
    catch (err) { document.getElementById("err").textContent = err.message; }
  };
}

// ---------- Router ----------
async function route() {
  clearInterval(chatTimer);
  const h = location.hash || (session.token ? "#/tailors" : "#/login");
  const parts = h.slice(2).split("/");
  renderNav();
  if (!session.token && !["login", "register"].includes(parts[0])) { location.hash = "#/login"; return; }
  try {
    switch (parts[0]) {
      case "register": return viewRegister();
      case "login": return viewLogin();
      case "tailors": return viewTailors();
      case "tailor": return viewTailor(parts[1]);
      case "designs": return viewDesigns();
      case "order": return parts[1] === "new" ? viewNewOrder(parts[2]) : viewOrder(parts[1]);
      case "orders": return viewOrders();
      case "chats": return viewChats();
      case "chat": return viewChat(parts[1]);
      case "profile": return viewProfile();
      default: location.hash = session.role === "tailor" ? "#/orders" : "#/tailors";
    }
  } catch (e) { app.innerHTML = `<div class="card err">${esc(e.message)}</div>`; }
}
window.addEventListener("hashchange", route);
route();
