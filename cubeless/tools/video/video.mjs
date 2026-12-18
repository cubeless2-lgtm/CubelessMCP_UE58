// Cubeless project launcher. Paths are relative to this file, never to received footage.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join, delimiter, isAbsolute } from "node:path";

const home = import.meta.dirname;
const skills = join(home, "../../../.agents/skills");
const bin = join(home, "ffmpeg/bin");
const cli = join(home, "node_modules/hyperframes/bin/hyperframes.mjs");
const args = process.argv.slice(2);
const env = { ...process.env };
const key = Object.keys(env).find(k => k.toLowerCase() === "path") || "PATH";
env[key] = [bin, env[key]].join(delimiter);
Object.assign(env, {
  NoDefaultCurrentDirectoryInExePath: "1",
  HYPERFRAMES_NO_TELEMETRY: "1",
  HYPERFRAMES_NO_UPDATE_CHECK: "1",
  HYPERFRAMES_SKIP_SKILLS: "1",
  HYPERFRAMES_CLI_ENTRY: import.meta.filename,
  HYPERFRAMES_FFMPEG_PATH: join(bin, "ffmpeg.exe"),
  HYPERFRAMES_FFPROBE_PATH: join(bin, "ffprobe.exe"),
  PYTHONUTF8: "1",
});
if (!env.HYPERFRAMES_BROWSER_PATH) {
  const browser = [env.ProgramFiles, env["ProgramFiles(x86)"], env.LOCALAPPDATA]
    .filter(Boolean).map(p => join(p, "Google/Chrome/Application/chrome.exe")).find(existsSync);
  if (browser) env.HYPERFRAMES_BROWSER_PATH = browser;
}
if (![cli, join(bin, "ffmpeg.exe"), join(bin, "ffprobe.exe")].every(existsSync)) {
  throw Error("Run cubeless/tools/video/install.ps1 first.");
}

let command = process.execPath;
switch (args[0]) {
  case "--ffmpeg-skill": {
    args.shift();
    const tool = args.shift();
    if (!tool || !/^[a-z_][a-z0-9_]*$/.test(tool)) throw Error("Specify a Python tool name.");
    command = "python.exe";
    args.unshift(join(skills, "ffmpeg-skill/scripts", tool + ".py"));
    break;
  }
  case "--ffmpeg":
  case "--ffprobe":
    command = join(bin, args.shift().slice(2) + ".exe");
    break;
  case "--script":
    args.shift();
    if (!args[0] || !isAbsolute(args[0])) throw Error("Specify an absolute helper path.");
    break;
  default:
    args.unshift(cli);
}
const result = spawnSync(command, args, { env, stdio: "inherit", windowsHide: true });
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
