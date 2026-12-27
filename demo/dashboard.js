const local = !!document.querySelector("meta[name=local-lab]");
const cities = [
  ["Seattle", 115, 85],
  ["Toronto", 201, 93],
  ["São Paulo", 267, 227],
  ["London", 360, 77],
  ["Lagos", 367, 167],
  ["Cape Town", 397, 248],
  ["Mumbai", 506, 142],
  ["Singapore", 568, 177],
  ["Tokyo", 639, 109],
  ["Sydney", 662, 248],
];
let records = [],
  filtered = [],
  model,
  city = -1,
  paused = false,
  busy = false,
  latency = [],
  limit = 12;
layout("Watchpost", "shield", "Python-Honeypot-System", [
  ["overview", "Overview", "home"],
  ["events", "Event stream", "pulse"],
  ["alerts", "Alerts", "warn"],
]);
$("source").href = local ? "/overview" : $("repo").href;
if (local) {
  text("source", "Lab overview ↗");
  text("subtitle", "Local lab · Latest 200 login attempts · Rule-based flags");
}
$("filter").innerHTML = [
  "All levels",
  "High",
  ...(local ? [] : ["Medium"]),
  "Low",
]
  .map((x) => "<option>" + x + "</option>")
  .join("");
$("head").innerHTML = [
  "Time (UTC)",
  "Source",
  "Location",
  "Attempts",
  "Score",
  "Level",
  "",
]
  .map((x) => "<th>" + x + "</th>")
  .join("");
function explain(r) {
  return local
    ? "Local lab flag from the recorded event."
    : r.attempts +
        " attempts in 5s · " +
        r.prior +
        " in the simulated prior window.";
}
function render() {
  const view = ["events", "alerts"].includes(location.hash.slice(1))
    ? location.hash.slice(1)
    : "overview";
  active(view);
  $("pair").hidden = local || view !== "overview";
  text(
    "title",
    view === "overview"
      ? "SSH monitoring"
      : view === "alerts"
        ? "High alerts"
        : "Event stream",
  );
  text(
    "tableTitle",
    view === "alerts"
      ? "Flagged activity"
      : local
        ? "Login attempts"
        : "Event windows",
  );
  const alerts = records.filter((r) => r.level === "High");
  const values = records.slice(0, 20).reverse();
  $("metrics").innerHTML =
    metric(
      "Attempts",
      records.reduce((v, r) => v + r.attempts, 0),
      local ? "Recent events" : "Last 10 minutes",
      "pulse",
      values.map((r) => r.attempts),
    ) +
    metric(
      "Unique sources",
      new Set(records.map((r) => r.source)).size,
      "Distinct addresses",
      "globe",
    ) +
    metric(
      "High alerts",
      alerts.length,
      local ? "Rule flagged" : "Above threshold",
      "warn",
      values.map((r) => +(r.level === "High")),
    ) +
    metric(
      "Feed latency",
      latency.length ? latency.at(-1) + " ms" : "—",
      "Last request",
      "clock",
      latency,
    );
  const latest = records[0];
  if (latest && !local) {
    const pct = latest.score * 100 + "%";
    $("ring").style.setProperty("--pct", pct);
    $("ring").style.setProperty(
      "--good",
      latest.level === "High"
        ? "var(--hot)"
        : latest.level === "Medium"
          ? "var(--mid)"
          : "var(--accent)",
    );
    text("score", latest.score.toFixed(3));
    text("latest", latest.source);
    text("reason", explain(latest));
    text("verdict", latest.level);
    $("verdict").className = latest.level;
    $("gauge").style.width = pct;
    text("threshold", "Threshold " + model.threshold.toFixed(3));
    const recent = cities.map((c, i) => records.find((r) => r.region === i));
    $("routes").innerHTML =
      cities
        .map(([name, x, y], i) =>
          recent[i] && (city < 0 || city === i)
            ? '<path d="M' +
              x +
              " " +
              y +
              " Q" +
              (x + 420) / 2 +
              " " +
              Math.max(4, y / 2 - 25) +
              ' 420 110"/>'
            : "",
        )
        .join("") + '<circle cx="420" cy="110" r="6" fill="var(--accent)"/>';
    if (!$("pins").children.length)
      cities.forEach(([name, x, y], i) => {
        const b = document.createElement("button");
        b.title = name;
        b.setAttribute("aria-label", name);
        b.style.left = x / 7.2 + "%";
        b.style.top = y / 3.6 + "%";
        b.onclick = () => {
          city = city === i ? -1 : i;
          limit = 12;
          render();
        };
        $("pins").append(b);
      });
    Array.from($("pins").children).forEach((b, i) => {
      b.className = recent[i]?.level || "";
      b.setAttribute("aria-pressed", city === i);
    });
    text(
      "place",
      city < 0 ? "Latest · " + latest.place : cities[city][0] + " selected",
    );
  }
  $("filter").disabled = view === "alerts";
  filtered = records.filter(
    (r) =>
      (city < 0 || city === r.region) &&
      (view === "alerts"
        ? r.level === "High"
        : !$("filter").selectedIndex || r.level === $("filter").value) &&
      (r.source + " " + r.place)
        .toLowerCase()
        .includes($("search").value.toLowerCase()),
  );
  $("rows").innerHTML = filtered
    .slice(0, limit)
    .map(
      (r, i) =>
        "<tr><td>" +
        clock(r.time) +
        "</td><td>" +
        esc(r.source) +
        "</td><td>" +
        esc(r.place) +
        "</td><td>" +
        r.attempts +
        "</td><td>" +
        (local ? "—" : r.score.toFixed(3)) +
        '</td><td><span class="tag ' +
        r.level +
        '">' +
        r.level +
        '</span></td><td><button class="link" data-row="' +
        i +
        '">Inspect ↗</button></td></tr>',
    )
    .join("");
  text(
    "count",
    Math.min(limit, filtered.length) + " of " + filtered.length + " records",
  );
  $("more").hidden = limit >= filtered.length;
  bindRows((r) =>
    openPanel(
      esc(r.source) + " · " + r.level,
      "<p>" +
        esc(r.time) +
        " · " +
        esc(r.place) +
        "</p><p>" +
        explain(r) +
        "</p>" +
        (local
          ? ""
          : "<p>Isolation Forest score " +
            r.score.toFixed(5) +
            " against " +
            model.threshold.toFixed(5) +
            ". An unusual pattern alone cannot confirm an attack.</p>"),
    ),
  );
}
async function poll() {
  if (paused || busy || document.hidden) return;
  busy = true;
  try {
    if (!local && !model) model = await get("/model.json");
    const start = performance.now(),
      data = await get("/api/events");
    if (paused) return;
    latency = [...latency.slice(-19), Math.round(performance.now() - start)];
    records = local
      ? data.map((r) => ({ ...r, attempts: 1, place: r.region }))
      : data.events.map((r) => {
          const score = model.scores[r.attempts - 1][r.prior];
          return {
            ...r,
            place: cities[r.region][0],
            score,
            level:
              score > model.threshold
                ? "High"
                : score > model.threshold * 0.9
                  ? "Medium"
                  : "Low",
          };
        });
    text("notice", "");
    text("live", local ? "Local lab" : "Simulation live");
    text(
      "note",
      "Updated " +
        clock(Date.now()) +
        " UTC · " +
        (local ? "Local data" : "Synthetic data only"),
    );
    render();
  } catch (e) {
    text("live", "Offline");
    text(
      "notice",
      "Feed unavailable. Showing the last successful response. Retrying every 5 seconds.",
    );
    console.error(e);
  } finally {
    busy = false;
  }
}
$("method").onclick = () => {
  if (model)
    openPanel(
      "Isolation Forest",
      "<p>Trained on 3,000 synthetic examples. A lookup table contains the model score for every supported pair of counts. High exceeds " +
        model.threshold.toFixed(4) +
        ". Medium exceeds 90% of that threshold. Scores are not probabilities.</p><p>On 1,000 synthetic validation samples, precision was " +
        model.metrics.precision_score +
        ", recall " +
        model.metrics.recall_score +
        " and F1 " +
        model.metrics.f1_score +
        ". Real-world performance is unknown.</p>",
    );
};
$("help").onclick = () =>
  openPanel(
    "Explore Watchpost",
    "<p>" +
      (local
        ? "Rule-based flags come from the local lab."
        : "The public feed simulates SSH activity. Pin colors show the latest level per city. Select a pin to filter the table. Summary cards always cover all windows.") +
      "</p><p>Pause to freeze the display. Inspect any row or export the filtered results.</p>",
  );
$("play").onclick = () => {
  paused = !paused;
  $("play").innerHTML =
    icon(paused ? "play" : "pause") + (paused ? "Resume feed" : "Pause feed");
  text("live", paused ? "Paused" : "Connecting");
  poll();
};
$("more").onclick = () => {
  limit += 12;
  render();
};
$("search").oninput = $("filter").onchange = () => {
  limit = 12;
  render();
};
$("clear").onclick = () => {
  city = -1;
  render();
};
window.onhashchange = () => {
  city = -1;
  limit = 12;
  $("search").value = "";
  $("filter").selectedIndex = 0;
  render();
};
document.addEventListener("visibilitychange", poll);
render();
poll();
setInterval(poll, 5000);
