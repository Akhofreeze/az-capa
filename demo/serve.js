const http = require("node:http");
const fs = require("node:fs/promises");
const path = require("node:path");

const SITE = path.resolve(__dirname, "..", "artifacts", "demo", "az-capa");
const TYPES = {
  ".html": "text/html", ".js": "application/javascript", ".css": "text/css",
  ".json": "application/json", ".svg": "image/svg+xml", ".txt": "text/plain",
};

function createPreviewServer() {
  return http.createServer(async (request, response) => {
    try {
      if (!["GET", "HEAD"].includes(request.method)) {
        response.writeHead(405, { Allow: "GET, HEAD" }).end("Static preview only.");
        return;
      }
      const url = new URL(request.url, "http://localhost");
      if (url.pathname === "/" || url.pathname === "/az-capa") {
        response.writeHead(302, { Location: "/az-capa/" }).end();
        return;
      }
      const pathname = decodeURIComponent(url.pathname);
      if (!pathname.startsWith("/az-capa/") || pathname.includes("\\")) {
        response.writeHead(404).end("Not found");
        return;
      }
      const relative = pathname.slice("/az-capa/".length) || "index.html";
      const filename = path.resolve(SITE, relative);
      if (!filename.startsWith(`${SITE}${path.sep}`)) {
        response.writeHead(404).end("Not found");
        return;
      }
      const content = await fs.readFile(filename);
      response.writeHead(200, {
        "Content-Type": TYPES[path.extname(filename)] || "text/plain",
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
      });
      response.end(request.method === "HEAD" ? undefined : content);
    } catch (error) {
      if (["ENOENT", "EISDIR", "ENOTDIR"].includes(error.code)) {
        response.writeHead(404).end("Not found");
      } else if (error instanceof URIError) {
        response.writeHead(400).end("Invalid URL");
      } else {
        console.error("Static preview failed", error);
        response.writeHead(500).end("Static preview failed.");
      }
    }
  });
}

if (require.main === module) {
  const port = Number(process.argv[2] || 4173);
  if (!Number.isInteger(port) || port < 1024 || port > 65535) throw new Error("Port must be between 1024 and 65535.");
  fs.access(path.join(SITE, "demo", "fixtures.json")).then(() => {
    const server = createPreviewServer();
    server.on("error", (error) => {
      console.error("Could not start demo preview", error);
      process.exitCode = 1;
    });
    server.listen(port, "127.0.0.1", () => console.log(`Demo preview: http://127.0.0.1:${port}/az-capa/ (Ctrl+C to stop)`));
  }).catch((error) => {
    console.error("Build the static demo with build-demo.ps1 before starting the preview.", error);
    process.exitCode = 1;
  });
}

module.exports = { createPreviewServer };
