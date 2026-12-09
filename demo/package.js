const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const { generateFixtures } = require("./generate-fixtures");

const root = path.resolve(__dirname, "..");
const output = path.join(root, "artifacts", "demo", "az-capa");
const coverageModelPath = path.join(root, "web", "js", "features", "coverage-report-model.js");
// Reuse the browser's classic script without maintaining a second contract validator.
const coverageValidators = vm.runInNewContext(
  fs.readFileSync(coverageModelPath, "utf8")
    + "\n({ validateCoverageProtection, coveragePrerequisiteDefinitions, coverageReportPrerequisites });",
  {}, { filename: coverageModelPath },
);

function filesIn(directory) {
  return fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const filename = path.join(directory, entry.name);
    if (entry.isSymbolicLink()) throw new Error(`Symbolic links are not allowed in static demo assets: ${filename}`);
    return entry.isDirectory() ? filesIn(filename) : [filename];
  });
}

function replaceOnce(source, marker, replacement) {
  assert.equal(source.split(marker).length, 2, `Expected exactly one packaging marker: ${marker}`);
  return source.replace(marker, () => replacement);
}

function validateCoverage(coverage) {
  coverageValidators.validateCoverageProtection(coverage);
  coverageValidators.coveragePrerequisiteDefinitions(coverage.metadata);
  for (const row of coverage.value) {
    coverageValidators.coverageReportPrerequisites(row, coverage.metadata);
  }
}

function validatePackage(directory) {
  const index = fs.readFileSync(path.join(directory, "index.html"), "utf8");
  assert(index.includes('<script src="demo/bootstrap.js"></script>'), "Demo bootstrap is missing.");
  assert(!index.includes("<!-- App extensions -->"), "Demo extension marker was not replaced.");
  const transport = fs.readFileSync(path.join(directory, "js", "shared", "transport.js"), "utf8");
  assert.equal(fs.readFileSync(path.join(directory, ".nojekyll"), "utf8"), "", "Pages must serve the generated files without Jekyll.");
  assert(transport.includes("createDemoTransport"), "Demo transport was not selected.");
  assert(!transport.includes("return fetch(url, options)"), "Production transport leaked into demo.");
  for (const match of index.matchAll(/\s(?:src|href)="([^"]+)"/g)) {
    const asset = match[1];
    if (/^(?:https?:|data:|#)/.test(asset)) continue;
    assert(!asset.startsWith("/"), `Root-relative asset will break project-site hosting: ${asset}`);
    assert(fs.statSync(path.join(directory, asset)).isFile(), `Missing demo asset: ${asset}`);
  }
  const fixture = JSON.parse(fs.readFileSync(path.join(directory, "demo", "fixtures.json"), "utf8"));
  assert(fixture.coverage.value.length > 20 && fixture.usage.capacityReservations.length > 20);
  validateCoverage(fixture.coverage);
  for (const filename of filesIn(directory)) {
    const relative = path.relative(directory, filename);
    assert([".html", ".js", ".css", ".svg", ".txt", ".json"].includes(path.extname(filename)) || ["LICENSE", ".nojekyll"].includes(relative),
      `Unexpected file in static demo: ${relative}`);
    assert(!/local\.settings|function_app|requirements|\.env/i.test(relative), `Forbidden demo content: ${relative}`);
    if (path.extname(filename) === ".json") assert.equal(relative, path.join("demo", "fixtures.json"));
  }
}

function buildDemo() {
  // Only this fixed generated directory is replaced, never a caller-provided path.
  for (const directory of [path.join(root, "artifacts"), path.join(root, "artifacts", "demo"), output]) {
    if (fs.existsSync(directory) && (fs.lstatSync(directory).isSymbolicLink() || !fs.statSync(directory).isDirectory())) {
      throw new Error(`Refusing to replace non-directory or linked output: ${directory}`);
    }
  }
  const web = path.join(root, "web");
  for (const filename of filesIn(web)) {
    assert([".html", ".js", ".css", ".svg", ".txt"].includes(path.extname(filename)), `Unexpected web asset: ${filename}`);
  }
  fs.rmSync(output, { recursive: true, force: true });
  fs.mkdirSync(output, { recursive: true });
  fs.cpSync(web, output, { recursive: true });
  fs.copyFileSync(path.join(root, "LICENSE"), path.join(output, "LICENSE"));
  fs.writeFileSync(path.join(output, ".nojekyll"), "");
  fs.mkdirSync(path.join(output, "demo"));
  for (const filename of ["bootstrap.js", "demo.css"]) {
    fs.copyFileSync(path.join(__dirname, filename), path.join(output, "demo", filename));
  }
  fs.copyFileSync(path.join(__dirname, "transport.js"), path.join(output, "js", "shared", "transport.js"));
  fs.writeFileSync(path.join(output, "demo", "fixtures.json"), `${JSON.stringify(generateFixtures(), null, 2)}\n`);
  const indexPath = path.join(output, "index.html");
  const index = replaceOnce(fs.readFileSync(indexPath, "utf8"), "<!-- App extensions -->",
    '<link rel="stylesheet" href="demo/demo.css" />\n  <script src="demo/bootstrap.js"></script>');
  fs.writeFileSync(indexPath, index);
  validatePackage(output);
  console.log(`Static demo: ${output}`);
  return output;
}

if (require.main === module) buildDemo();
module.exports = { buildDemo, validatePackage, validateCoverage };
