const $ = (id) => document.getElementById(id);
let view,
  activity = false,
  seq = 0;
const examples = [
  "What should I do about missing SSI?",
  "How do I investigate a cash break?",
  "Co zrobić, gdy wystąpi błąd rozrachunku?",
  "What belongs in a shift handover?",
];
function el(tag, text, cls = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = cls;
  return node;
}
function button(text, fn, cls) {
  const b = el("button", text, cls);
  b.type = "button";
  b.onclick = fn;
  return b;
}
async function request(path, data) {
  const r = await fetch(
    path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Recall": "1" },
          body: JSON.stringify(data),
        }
      : {},
  );
  if (!r.headers.get("content-type")?.includes("json"))
    throw Error("Server unavailable. Refresh to retry.");
  const value = await r.json();
  if (!r.ok) throw Error(value.error);
  return value;
}
function showError(e) {
  $("error").textContent = e.message;
}
function draw() {
  $("list").replaceChildren();
  $("notes").classList.toggle("selected", !activity);
  $("history").classList.toggle("selected", activity);
  if (activity) {
    for (const e of view.events) {
      let d = el("div", e.action + " · Note #" + e.note, "event");
      d.append(el("div", new Date(e.stamp).toLocaleString(), "meta"));
      $("list").append(d);
    }
    return;
  }
  for (const n of view.notes) {
    const d = el("details", ""),
      s = el("summary", "");
    s.append(
      el("span", n.status, "pill " + n.status),
      el("b", n.topic),
      el("div", "#" + n.id + (n.source ? " · " + n.source : ""), "meta"),
    );
    d.append(s);
    if (n.status !== "Forgotten") {
      d.append(
        el("div", "Valid through " + n.expires + " UTC", "meta"),
        el("p", n.body),
      );
      if (n.status === "Pending") {
        d.open = true;
        d.append(
          button(
            "Approve",
            () => {
              if (
                confirm(
                  "Replace any approved note for this topic? Pending alternatives remain available.",
                )
              )
                change({ action: "Approve", id: n.id });
            },
            "primary",
          ),
        );
      }
      d.append(
        button(
          "Forget",
          () => {
            if (
              confirm(
                "Clear this note and its source? Activity metadata will remain.",
              )
            )
              change({ action: "Forget", id: n.id });
          },
          "danger",
        ),
      );
    } else d.append(el("p", "Content and reference removed."));
    $("list").append(d);
  }
}
function reset() {
  seq++;
  $("run").disabled = false;
  $("error").textContent = "";
  $("result").replaceChildren(
    el("small", "READY"),
    el("h2", "Ask about an operational case"),
    el(
      "p",
      "Recall checks approved notes for the selected client. Expand a note to inspect its source.",
    ),
  );
}
async function load() {
  reset();
  const current = seq;
  view = null;
  $("examples").replaceChildren();
  $("new").disabled = $("run").disabled = true;
  $("list").replaceChildren();
  try {
    const data = await request(
      "/memory?client=" +
        encodeURIComponent($("client").value || "Northstar Capital"),
    );
    if (current !== seq) return;
    view = data;
    $("client").replaceChildren(...view.clients.map((c) => new Option(c, c)));
    $("client").value = view.client;
    $("topic").replaceChildren(...view.topics.map((t) => new Option(t, t)));
    $("mode").textContent = view.model
      ? "Local model + evidence"
      : "Evidence only";
    $("engine").textContent = view.engine;
    $("examples").replaceChildren(
      ...view.topics.map((t, i) =>
        button(t, () => {
          $("q").value = examples[i];
          $("query").requestSubmit();
        }),
      ),
    );
    $("new").disabled = $("run").disabled = false;
    draw();
  } catch (e) {
    showError(e);
  }
}
async function change(data) {
  reset();
  try {
    await request("/memory", { client: view.client, rev: view.rev, ...data });
    activity = false;
    await load();
  } catch (e) {
    showError(e);
  }
}
$("query").onsubmit = async (e) => {
  e.preventDefault();
  if (!view || view.client !== $("client").value) return;
  const question = $("q").value,
    current = ++seq;
  $("run").disabled = true;
  $("error").textContent = "";
  const box = $("result");
  box.textContent = "Checking client memory…";
  try {
    const r = await request("/ask", { client: view.client, question });
    if (current !== seq) return;
    if (r.rev !== undefined && r.rev !== view.rev) {
      await load();
      throw Error("Memory changed. Please ask again.");
    }
    box.replaceChildren(
      el("small", r.note ? "APPROVED EVIDENCE" : "HUMAN REVIEW"),
      el(
        "h2",
        r.note ? r.note.topic + " · " + r.note.source : "Guidance withheld",
      ),
      el("p", r.answer),
    );
    if (r.draft)
      box.append(el("small", "UNVERIFIED LOCAL DRAFT"), el("p", r.draft));
    box.append(el("div", r.trace.join("  →  "), "meta"));
  } catch (e) {
    if (current === seq) {
      box.textContent = "No result.";
      showError(e);
    }
  } finally {
    if (current === seq) $("run").disabled = false;
  }
};
$("q").oninput = () => {
  if (view && view.client === $("client").value && !$("new").disabled) reset();
};
$("client").onchange = () => {
  activity = false;
  $("q").value = examples[0];
  load();
};
$("refresh").onclick = load;
$("notes").onclick = () => {
  if (view) {
    activity = false;
    draw();
  }
};
$("history").onclick = () => {
  if (view) {
    activity = true;
    draw();
  }
};
$("new").onclick = () => {
  $("proposal").reset();
  $("context").textContent = view.client + " · Requires manual approval";
  $("modal").showModal();
};
$("cancel").onclick = () => $("modal").close();
$("proposal").onsubmit = (e) => {
  e.preventDefault();
  $("modal").close();
  change({
    action: "Propose",
    topic: $("topic").value,
    body: $("body").value,
    source: $("source").value,
    days: Number($("days").value),
  });
};
load();
