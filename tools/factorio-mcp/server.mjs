#!/usr/bin/env node
// factorio-mcp: minimal MCP stdio server that drives a running Factorio game over RCON.
//
// Env:
//   FACTORIO_RCON_HOST      (default 127.0.0.1)
//   FACTORIO_RCON_PORT      (default 25575)
//   FACTORIO_RCON_PASSWORD  (default "")
//
// Tools: execute_lua, rcon, screenshot, game_info
import net from "node:net";
import fs from "node:fs";
import path from "node:path";

const HOST = process.env.FACTORIO_RCON_HOST || "127.0.0.1";
const PORT = Number(process.env.FACTORIO_RCON_PORT || 25575);
const PASSWORD = process.env.FACTORIO_RCON_PASSWORD || "";

const SERVER_DATA_AUTH = 3;
const SERVER_DATA_EXECCOMMAND = 2;
const SERVER_DATA_AUTH_RESPONSE = 2;
const SERVER_DATA_RESPONSE_VALUE = 0;

class Rcon {
  constructor() {
    this.socket = null;
    this.buffer = Buffer.alloc(0);
    this.pending = new Map();
    this.nextId = 1;
    this.authed = false;
  }

  connect() {
    if (this.socket && !this.socket.destroyed) return Promise.resolve();
    return new Promise((resolve, reject) => {
      const sock = net.createConnection({ host: HOST, port: PORT });
      this.socket = sock;
      sock.on("data", (d) => this._onData(d));
      sock.on("error", (e) => {
        for (const { reject: rj } of this.pending.values()) rj(e);
        this.pending.clear();
        this.authed = false;
        reject(e);
      });
      sock.on("close", () => {
        this.authed = false;
        for (const { reject: rj } of this.pending.values()) rj(new Error("rcon connection closed"));
        this.pending.clear();
      });
      sock.on("connect", () => {
        this._send(SERVER_DATA_AUTH, PASSWORD)
          .then(() => {
            this.authed = true;
            resolve();
          })
          .catch(reject);
      });
    });
  }

  _onData(chunk) {
    this.buffer = Buffer.concat([this.buffer, chunk]);
    for (;;) {
      if (this.buffer.length < 4) return;
      const size = this.buffer.readInt32LE(0);
      if (this.buffer.length < 4 + size) return;
      const id = this.buffer.readInt32LE(4);
      const type = this.buffer.readInt32LE(8);
      const body = this.buffer.subarray(12, 4 + size).toString("utf8").replace(/\0+$/, "");
      this.buffer = this.buffer.subarray(4 + size);
      const entry = this.pending.get(id);
      if (entry) {
        this.pending.delete(id);
        if (type === SERVER_DATA_AUTH_RESPONSE && id === -1) entry.reject(new Error("rcon auth failed"));
        else entry.resolve(body);
      }
    }
  }

  _send(type, body) {
    const id = this.nextId++;
    const bodyBuf = Buffer.from(body, "utf8");
    const size = 4 + 4 + bodyBuf.length + 2;
    const packet = Buffer.alloc(4 + size);
    packet.writeInt32LE(size, 0);
    packet.writeInt32LE(id, 4);
    packet.writeInt32LE(type, 8);
    bodyBuf.copy(packet, 12);
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.socket.write(packet);
      setTimeout(() => {
        if (this.pending.has(id)) {
          this.pending.delete(id);
          reject(new Error("rcon timeout"));
        }
      }, 60000);
    });
  }

  async command(cmd) {
    await this.connect();
    return this._send(SERVER_DATA_EXECCOMMAND, cmd);
  }
}

const rcon = new Rcon();

function text(s) {
  return { content: [{ type: "text", text: s }] };
}

const TOOLS = [
  {
    name: "execute_lua",
    description:
      "Run Lua in the running Factorio game (console command /c). " +
      "Use rcon.print() to return data - print() only goes to the in-game console.",
    inputSchema: {
      type: "object",
      properties: { code: { type: "string", description: "Lua source" } },
      required: ["code"],
    },
  },
  {
    name: "rcon",
    description: "Send a raw console command over RCON, e.g. '/time' or 'c game.print(1)'.",
    inputSchema: {
      type: "object",
      properties: { command: { type: "string" } },
      required: ["command"],
    },
  },
  {
    name: "screenshot",
    description:
      "Take a world screenshot and save it to the game's script-output folder. Returns the absolute file path.",
    inputSchema: {
      type: "object",
      properties: {
        name: { type: "string", description: "file name, e.g. ramp.png" },
        x: { type: "number" },
        y: { type: "number" },
        zoom: { type: "number", description: "1 = normal, 2 = zoomed in" },
        width: { type: "number" },
        height: { type: "number" },
        show_gui: { type: "boolean" },
      },
      required: ["name", "x", "y"],
    },
  },
  {
    name: "game_info",
    description: "Returns game version, tick, surface name and the active mod list.",
    inputSchema: { type: "object", properties: {} },
  },
];

async function callTool(name, args) {
  if (name === "execute_lua") {
    const out = await rcon.command("/c " + args.code);
    return text(out && out.length ? out : "(no output)");
  }
  if (name === "rcon") {
    const out = await rcon.command(args.command);
    return text(out && out.length ? out : "(no output)");
  }
  if (name === "screenshot") {
    const name_ = args.name.endsWith(".png") ? args.name : args.name + ".png";
    const parts = [
      `path = ${JSON.stringify(name_)}`,
      `position = {x = ${args.x}, y = ${args.y}}`,
      `zoom = ${args.zoom ?? 1}`,
      `show_gui = ${args.show_gui ? "true" : "false"}`,
    ];
    if (args.width && args.height) parts.push(`resolution = {${args.width}, ${args.height}}`);
    const code = `game.take_screenshot{${parts.join(", ")}}`;
    await rcon.command("/c " + code);
    const outDir = process.env.FACTORIO_SCRIPT_OUTPUT;
    return text(
      outDir
        ? `saved to ${path.join(outDir, name_)}`
        : `screenshot requested: script-output/${name_}`
    );
  }
  if (name === "game_info") {
    const code = `local p = game.player or game.players[1]
rcon.print("tick=" .. game.tick)
rcon.print("surface=" .. p.surface.name)
local t = {}
for k, v in pairs(script.active_mods) do t[#t+1] = k .. " " .. v end
table.sort(t)
rcon.print("mods=" .. table.concat(t, ", "))`;
    const out = await rcon.command("/c " + code);
    return text(out);
  }
  throw new Error("unknown tool " + name);
}

// ---------------------------------------------------------------- MCP stdio
let buf = "";
process.stdin.on("data", (d) => {
  buf += d.toString("utf8");
  let idx;
  while ((idx = buf.indexOf("\n")) >= 0) {
    const line = buf.slice(0, idx).trim();
    buf = buf.slice(idx + 1);
    if (line) handle(line);
  }
});

function send(obj) {
  const s = JSON.stringify(obj);
  process.stdout.write(s + "\n");
}

async function handle(line) {
  let msg;
  try {
    msg = JSON.parse(line);
  } catch {
    return;
  }
  const { id, method, params } = msg;
  if (method === "initialize") {
    send({
      jsonrpc: "2.0",
      id,
      result: {
        protocolVersion: params?.protocolVersion || "2024-11-05",
        capabilities: { tools: {} },
        serverInfo: { name: "factorio-mcp", version: "0.1.0" },
      },
    });
    return;
  }
  if (method === "notifications/initialized" || method === "notifications/cancelled") return;
  if (method === "ping") {
    send({ jsonrpc: "2.0", id, result: {} });
    return;
  }
  if (method === "tools/list") {
    send({ jsonrpc: "2.0", id, result: { tools: TOOLS } });
    return;
  }
  if (method === "tools/call") {
    try {
      const result = await callTool(params.name, params.arguments || {});
      send({ jsonrpc: "2.0", id, result });
    } catch (e) {
      send({
        jsonrpc: "2.0",
        id,
        result: { content: [{ type: "text", text: "error: " + (e?.message || e) }], isError: true },
      });
    }
    return;
  }
  if (id !== undefined) {
    send({ jsonrpc: "2.0", id, error: { code: -32601, message: "method not found: " + method } });
  }
}

process.stdin.on("end", () => process.exit(0));
void fs;
