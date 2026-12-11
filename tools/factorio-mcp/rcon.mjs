#!/usr/bin/env node
// RCON command line used for testing; same protocol code as server.mjs.
//   node rcon.mjs "c print(1)"
//   node rcon.mjs -f script.lua        (sends "c <file contents>")
import net from "node:net";
import fs from "node:fs";

const HOST = process.env.FACTORIO_RCON_HOST || "127.0.0.1";
const PORT = Number(process.env.FACTORIO_RCON_PORT || 25575);
const PASSWORD = process.env.FACTORIO_RCON_PASSWORD || "qoder";

const AUTH = 3, EXEC = 2, AUTH_RESPONSE = 2, RESPONSE = 0;

const sock = net.createConnection({ host: HOST, port: PORT });
let buf = Buffer.alloc(0);
let nextId = 1;
const pending = new Map();

sock.on("data", (d) => {
  buf = Buffer.concat([buf, d]);
  for (;;) {
    if (buf.length < 4) return;
    const size = buf.readInt32LE(0);
    if (buf.length < 4 + size) return;
    const id = buf.readInt32LE(4);
    const type = buf.readInt32LE(8);
    const body = buf.subarray(12, 4 + size).toString("utf8").replace(/\0+$/, "");
    buf = buf.subarray(4 + size);
    const e = pending.get(id);
    if (!e) continue;
    pending.delete(id);
    if (type === AUTH_RESPONSE && id === -1) e.reject(new Error("auth failed"));
    else e.resolve(body);
  }
});
sock.on("error", (e) => {
  console.error("rcon error:", e.message);
  process.exit(1);
});

function send(type, body) {
  const id = nextId++;
  const b = Buffer.from(body, "utf8");
  const size = 4 + 4 + b.length + 2;
  const p = Buffer.alloc(4 + size);
  p.writeInt32LE(size, 0);
  p.writeInt32LE(id, 4);
  p.writeInt32LE(type, 8);
  b.copy(p, 12);
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    sock.write(p);
    setTimeout(() => {
      if (pending.has(id)) {
        pending.delete(id);
        reject(new Error("timeout"));
      }
    }, 120000);
  });
}

sock.on("connect", async () => {
  try {
    await send(AUTH, PASSWORD);
    const args = process.argv.slice(2);
    let cmd;
    if (args[0] === "-f") {
      cmd = "/c " + fs.readFileSync(args[1], "utf8");
    } else {
      cmd = args.join(" ");
    }
    const out = await send(EXEC, cmd);
    if (out) console.log(out);
    sock.end();
    process.exit(0);
  } catch (e) {
    console.error("failed:", e.message);
    process.exit(1);
  }
});
