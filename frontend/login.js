if (Auth.token) location.href = "index.html";
let mode = "login";

function setMode(m) {
  mode = m;
  document.querySelectorAll(".reg").forEach((e) => { e.hidden = m === "login"; });
  $("tab_login").classList.toggle("on", m === "login");
  $("tab_reg").classList.toggle("on", m === "register");
  $("submit").textContent = T()[m === "login" ? "login" : "register"];
  $("password").autocomplete = m === "login" ? "current-password" : "new-password";
  $("err").textContent = "";
}
function onLang() { setMode(mode); }

$("tab_login").onclick = () => setMode("login");
$("tab_reg").onclick = () => setMode("register");
$("af").onsubmit = async (e) => {
  e.preventDefault();
  $("err").textContent = "";
  const body = { phone: $("phone").value.trim(), password: $("password").value };
  if (mode === "register") { body.name = $("name").value.trim(); body.district = $("district").value; }
  $("submit").disabled = true;
  try {
    const d = await api("/api/" + mode, { method: "POST", body });
    Auth.set(d.token, d.user);
    location.href = "index.html";
  } catch (er) { $("err").textContent = er.message; }
  $("submit").disabled = false;
};

initLang();
setMode("login");
api("/api/options").then((o) => {
  $("district").innerHTML = o.locations.map((l) => `<option>${l}</option>`).join("");
}).catch(() => {});
