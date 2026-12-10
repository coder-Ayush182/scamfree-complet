const { existsSync } = require("node:fs");
const { spawn } = require("node:child_process");
const path = require("node:path");

const rootDir = path.resolve(__dirname, "..");
const backendDir = path.join(rootDir, "backend");
const frontendDir = path.join(rootDir, "frontend");
const isWindows = process.platform === "win32";

const virtualEnvPython = path.join(
  backendDir,
  isWindows ? ".venv\\Scripts\\python.exe" : ".venv/bin/python",
);
const pythonCommand =
  process.env.PYTHON ||
  (existsSync(virtualEnvPython)
    ? virtualEnvPython
    : isWindows
      ? "py"
      : "python3");

const processes = [
  spawn(
    pythonCommand,
    ["-m", "uvicorn", "main:app", "--reload", "--port", "8000"],
    {
      cwd: backendDir,
      stdio: "inherit",
      shell: false,
    },
  ),
  spawn(process.execPath, [process.env.npm_execpath, "run", "dev"], {
    cwd: frontendDir,
    stdio: "inherit",
    shell: false,
  }),
];

let shuttingDown = false;

function shutdown(exitCode = 0) {
  if (shuttingDown) {
    return;
  }

  shuttingDown = true;
  for (const child of processes) {
    if (!child.killed) {
      child.kill();
    }
  }
  process.exit(exitCode);
}

for (const child of processes) {
  child.on("error", (error) => {
    console.error(`Failed to start a development process: ${error.message}`);
    shutdown(1);
  });

  child.on("exit", (code, signal) => {
    if (!shuttingDown) {
      const reason = signal ? `signal ${signal}` : `code ${code ?? 1}`;
      console.error(`A development process stopped (${reason}).`);
      shutdown(code ?? 1);
    }
  });
}

process.on("SIGINT", () => shutdown(0));
process.on("SIGTERM", () => shutdown(0));
