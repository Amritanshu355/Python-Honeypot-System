const $ = (id) => document.getElementById(id);
const icons = {
  logo: "M3 13l5 5L21 5M3 6l5 5 5-5",
  shield: "M12 2l9 4v6q0 6-9 10-9-4-9-10V6z M8 12l3 3 5-6",
  menu: "M3 5h18v14H3z M9 5v14",
  home: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  history: "M3 11a9 9 0 1 1 2 7M3 4v7h6M12 7v5l4 2",
  flask: "M9 3h6M10 3v7L4 20h16L14 10V3M8 14h8",
  play: "M6 4v16l14-8z",
  pause: "M8 5v14M16 5v14",
  git: "M6 3v12m12-6v3q0 5-9 5 M6 15a3 3 0 1 0 .01 0M18 3a3 3 0 1 0 .01 0",
  theme: "M20 15A9 9 0 0 1 9 3a9 9 0 1 0 11 12Z",
  download: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
  pulse: "M2 12h5l3-8 4 16 3-8h5",
  check: "M8 12l3 3 6-6M12 2a10 10 0 1 1-.01 0",
  clock: "M12 6v6l4 2M12 2a10 10 0 1 1-.01 0",
  stack: "M3 7l9-5 9 5-9 5zM3 12l9 5 9-5M3 17l9 5 9-5",
  warn: "M12 3l10 18H2zM12 10v4m0 3v.2",
  globe: "M12 2a10 10 0 1 1-.01 0M2 12h20M12 2Q2 12 12 22Q22 12 12 2",
  help: "M12 2a10 10 0 1 1-.01 0M9 9a3 3 0 1 1 4 3l-1 2m0 3v.1",
  list: "M4 6h16M4 12h16M4 18h16",
  close: "M6 6l12 12M6 18 18 6",
};
function icon(name) {
  return (
    '<svg aria-hidden="true" class="icon" viewBox="0 0 24 24"><path d="' +
    icons[name] +
    '"/></svg>'
  );
}
function esc(x) {
  return String(x).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
}
function openPanel(title, html) {
  $("modalTitle").textContent = title;
  $("content").innerHTML = html;
  if (!$("panel").open) $("panel").showModal();
}
function layout(name, logo, repo, links) {
  $("logo").innerHTML = "<b>" + icon(logo) + "</b><span>" + name + "</span>";
  $("nav").innerHTML = links
    .map(
      ([id, txt, ico]) =>
        '<a href="#' +
        id +
        '" title="' +
        txt +
        '" aria-label="' +
        txt +
        '">' +
        icon(ico) +
        "<span>" +
        txt +
        "</span></a>",
    )
    .join("");
  $("repo").href = "https://github.com/Amritanshu355/" + repo;
  document
    .querySelectorAll("[data-i]")
    .forEach((b) => b.insertAdjacentHTML("afterbegin", icon(b.dataset.i)));
  $("collapse").onclick = () => document.body.classList.toggle("compact");
  $("theme").onclick = () => {
    document.documentElement.classList.toggle("dark");
    try {
      localStorage.setItem(
        "dark",
        document.documentElement.classList.contains("dark"),
      );
    } catch {}
  };
  try {
    if (localStorage.getItem("dark") !== null)
      document.documentElement.classList.toggle(
        "dark",
        localStorage.getItem("dark") === "true",
      );
  } catch {}
  $("close").onclick = () => $("panel").close();
  $("export").onclick = () => {
    openPanel(
      "Export report",
      '<p>Save the filtered records or print the current dashboard. Choose Save as PDF in the print dialog for a PDF copy.</p><div class="flex"><button id="save" class="primary">JSON data</button><button id="print">Print / PDF</button></div>',
    );
    $("save").onclick = () => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(
        new Blob([JSON.stringify(filtered, null, 2)], {
          type: "application/json",
        }),
      );
      a.download = name + "-" + Date.now() + ".json";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      $("panel").close();
    };
    $("print").onclick = () => {
      $("panel").close();
      window.print();
    };
  };
}
function active(id) {
  document.querySelectorAll("nav a").forEach((a) => {
    a.classList.toggle("active", a.hash === "#" + id);
    if (a.hash === "#" + id) $("crumb").textContent = a.title;
  });
}
function metric(label, val, note, ico, points = []) {
  const coords = points
    .map((v, i) =>
      [
        (i * 80) / Math.max(1, points.length - 1),
        31 - (27 * v) / Math.max(1, ...points),
      ].join(","),
    )
    .join(" ");
  return (
    '<article><div class="flex">' +
    icon(ico) +
    esc(label) +
    '</div><b class="metric">' +
    esc(val) +
    "</b><small>" +
    esc(note) +
    "</small>" +
    (points.length > 1
      ? '<svg class="spark" viewBox="0 0 80 34"><polygon fill="var(--tint)" points="0,34 ' +
        coords +
        ' 80,34"/><polyline fill="none" points="' +
        coords +
        '" stroke="var(--accent)" stroke-width="1.8"/></svg>'
      : "") +
    "</article>"
  );
}
function clock(v) {
  return new Date(v).toISOString().slice(11, 19);
}
function text(id, v) {
  $(id).textContent = v;
}
function bindRows(fn) {
  document
    .querySelectorAll("[data-row]")
    .forEach((b) => (b.onclick = () => fn(filtered[Number(b.dataset.row)])));
}
async function get(url) {
  const r = await fetch(url, {
    cache: "no-store",
    signal: AbortSignal.timeout(8000),
  });
  if (!r.ok) throw Error("HTTP " + r.status);
  return r.json();
}
