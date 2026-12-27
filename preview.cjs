const http = require("node:http"),
  fs = require("node:fs"),
  path = require("node:path");
const dir = path.join(__dirname, "demo");
const mime = {
  ".svg": "image/svg+xml",
  ".css": "text/css",
  ".html": "text/html",
  ".js": "text/javascript",
  ".json": "application/json",
};
http
  .createServer((req, res) => {
    const name =
      new URL(req.url, "http://localhost").pathname.slice(1) || "index.html";
    if (
      /^api\/(events|users)$/.test(name) &&
      fs.existsSync(path.join(dir, name + ".js"))
    ) {
      res.status = (n) => {
        res.statusCode = n;
        return res;
      };
      res.json = (data) => {
        res.setHeader("Content-Type", "application/json");
        res.end(JSON.stringify(data));
      };
      return require("./demo/" + name + ".js")(req, res);
    }
    if (
      !/^[\w-]+\.(css|html|js|json|svg)$/.test(name) ||
      !fs.existsSync(path.join(dir, name))
    ) {
      res.writeHead(404);
      return res.end();
    }
    res.setHeader("Content-Type", mime[path.extname(name)]);
    fs.createReadStream(path.join(dir, name)).pipe(res);
  })
  .listen(Number(process.env.PORT || 8080), "127.0.0.1");
