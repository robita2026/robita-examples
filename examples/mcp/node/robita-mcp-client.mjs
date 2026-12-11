#!/usr/bin/env node
/**
 * Zero-dependency Node.js 20+ Streamable HTTP MCP client for Robita.
 *
 * Usage:
 *   ROBITA_API_KEY="pat_..." node robita-mcp-client.mjs
 *   ROBITA_API_KEY="pat_..." node robita-mcp-client.mjs robita_whoami
 */

const MCP_URL = (process.env.ROBITA_MCP_URL || 'https://chat.robita.tech/api/v1/mcp').replace(/\/+$/, '');
const API_KEY = process.env.ROBITA_API_KEY || '';
let protocolVersion = '2025-11-25';
let nextId = 1;

if (!API_KEY) {
  console.error('Error: set ROBITA_API_KEY="pat_..." before running.');
  process.exit(1);
}

async function rpc(method, params = {}, includeVersionHeader = true) {
  const headers = {
    Authorization: `Bearer ${API_KEY}`,
    'Content-Type': 'application/json',
    Accept: 'application/json',
  };
  if (includeVersionHeader) {
    headers['MCP-Protocol-Version'] = protocolVersion;
  }

  const res = await fetch(MCP_URL, {
    method: 'POST',
    headers,
    body: JSON.stringify({ jsonrpc: '2.0', id: nextId++, method, params }),
  });

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: ${await res.text()}`);
  }
  const body = await res.json();
  if (body.error) {
    throw new Error(`MCP error ${JSON.stringify(body.error)}`);
  }
  return body.result ?? {};
}

async function main() {
  const init = await rpc(
    'initialize',
    {
      protocolVersion,
      capabilities: {},
      clientInfo: { name: 'robita-examples-node', version: '1.0.0' },
    },
    false,
  );
  if (typeof init.protocolVersion === 'string') {
    protocolVersion = init.protocolVersion;
  }
  console.log('Connected to Robita MCP:', JSON.stringify(init.serverInfo ?? {}, null, 2));

  const { tools = [] } = await rpc('tools/list');
  console.log(`\nAvailable tools (${tools.length}):`);
  for (const t of tools) {
    console.log(`  - ${t.name}: ${t.title || (t.description || '').slice(0, 80)}`);
  }

  const toolToCall = process.argv[2];
  if (toolToCall) {
    const rawArgs = process.argv[3] ? JSON.parse(process.argv[3]) : {};
    console.log(`\nCalling ${toolToCall}...`);
    const result = await rpc('tools/call', { name: toolToCall, arguments: rawArgs });
    console.log(JSON.stringify(result, null, 2));
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
