// Generate one reproducible synthetic event window per five-second clock tick.
function windowAt(tick) {
  let n = tick | 0;
  function next(max) {
    n = (Math.imul(n, 1664525) + 1013904223) | 0;
    n ^= n >>> 13;
    return (n >>> 0) % max;
  }
  const region = next(10),
    rare = next(9) === 0;
  const attempts = rare ? 12 + next(29) : 1 + next(5) + next(5);
  const prior = rare ? 3 + next(14) : next(5);
  return {
    tick,
    time: new Date(tick * 5000).toISOString(),
    region,
    source: "192.0.2." + (region * 20 + 1 + next(16)),
    attempts,
    prior,
  };
}
module.exports = (req, res) => {
  if (req.method !== "GET") return res.status(405).end();
  const tick = Math.floor(Date.now() / 5000);
  res.setHeader("Cache-Control", "no-store");
  res.json({
    simulated: true,
    events: Array.from({ length: 120 }, (_, i) => windowAt(tick - i)),
  });
};
