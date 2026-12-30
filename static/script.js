const $ = id => document.getElementById(id);
let items = [];

function el(tag, text, cls) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function row(left, right, cls = "") {
  const div = el("div", "", "row " + cls);
  div.append(el("span", left), el("span", "₹" + right));
  return div;
}
async function api(url, options) {
  const res = await fetch(url, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Server error. Check that MySQL is running.");
  return data;
}

function drawCart() {
  $("cart").replaceChildren(...items.map((item, i) => {
    const li = el("li", "");
    const remove = el("button", "Remove");
    remove.onclick = () => { items.splice(i, 1); drawCart(); };
    li.append(el("span", `${item.name}  ₹${item.amount}`), remove);
    return li;
  }));
}

function showReceipt(r) {
  $("rBar").textContent = r.bar_name;
  $("rMeta").textContent = `Bill no. ${r.id}, ${r.date}`;
  $("rItems").replaceChildren(...r.items.map(i => row(i.name, i.amount)));
  $("rTotals").replaceChildren(
    row("Product amount", r.subtotal),
    row("GST 18%", r.gst),
    row("Total incl. GST", (Number(r.subtotal) + Number(r.gst)).toFixed(2)),
    row("Bar charge", r.bar_charge),
    row("You pay", r.total, "total"));
  $("qr").src = r.qr;
  const paper = $("receipt");
  paper.hidden = false;
  paper.classList.remove("printing");
  void paper.offsetWidth; // restart animation
  paper.classList.add("printing");
  paper.scrollIntoView({ behavior: "smooth" });
}

async function loadHistory() {
  const list = await api("/api/receipts");
  $("history").replaceChildren(...list.map(r => {
    const li = el("li", "");
    const view = el("button", "View");
    view.onclick = async () => showReceipt(await api(`/api/receipts/${r.id}`));
    li.append(el("span", `#${r.id}  ₹${r.total}  ${r.date}`), view);
    return li;
  }));
}

$("addForm").onsubmit = e => {
  e.preventDefault();
  items.push({ name: $("name").value.trim(), amount: $("amount").value });
  e.target.reset();
  $("name").focus();
  drawCart();
};

$("show").onclick = async () => {
  $("error").textContent = "";
  $("show").disabled = true;
  try {
    const receipt = await api("/api/receipts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items, bar_charge: $("charge").checked })
    });
    items = [];
    drawCart();
    showReceipt(receipt);
    await loadHistory();
  } catch (err) {
    $("error").textContent = err.message;
  } finally {
    $("show").disabled = false;
  }
};

$("print").onclick = () => window.print();
loadHistory().catch(err => $("error").textContent = err.message);
