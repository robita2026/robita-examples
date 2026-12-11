#!/usr/bin/env node
/**
 * Zero-dependency Node.js 20+ Streamable HTTP MCP client for Robita.
 *
 * QUICK START & TIPS:
 *   1. Ensure Node.js 20+ is installed (`node --version`) so built-in `fetch` exists.
 *   2. Create a Personal API Key in Robita -> Settings -> API Keys & Connected Agents.
 *      Tip: Enable `mcp:self` to run `robita_whoami`, and `mcp:ask` to run `robita_chat`.
 *   3. Run:
 *        export ROBITA_API_KEY="pat_your_key_here"
 *        node robita-mcp-client.mjs
 *        node robita-mcp-client.mjs robita_whoami
 *        node robita-mcp-client.mjs robita_chat '{"message":"Summarize my workspace"}'
 */

function stripTrailingSlashes(url) {
  let clean = url;
  while (clean.endsWith('/')) {
    clean = clean.slice(0, -1);
  }
  return clean;
}

const MCP_URL = stripTrailingSlashes(process.env.ROBITA_MCP_URL || 'https://chat.robita.tech/api/v1/mcp');
const API_KEY = process.env.ROBITA_API_KEY || '';

// Negotiated during `initialize`; sent on every subsequent call in `MCP-Protocol-Version`.
let protocolVersion = '2025-11-25';
let nextRequestId = 1;

if (!API_KEY) {
  console.error('Tip: Set ROBITA_API_KEY first, e.g.:');
  console.error('  ROBITA_API_KEY="pat_your_key" node robita-mcp-client.mjs robita_whoami');
  process.exit(1);
}

/**
 * Send one stateless JSON-RPC 2.0 request to Robita's Streamable HTTP MCP server.
 *
 * @param {string} method - JSON-RPC method name (`initialize`, `tools/list`, `tools/call`)
 * @param {Record<string, unknown>} params - Method parameters object
 * @param {boolean} includeVersionHeader - Omit on `initialize`, include afterwards
 */
async function rpc(method, params = {}, includeVersionHeader = true) {
  const headers = {
    Authorization: `Bearer ${API_KEY}`,
    'Content-Type': 'application/json',
    Accept: 'application/json',
  };
  if (includeVersionHeader) {
    headers['MCP-Protocol-Version'] = protocolVersion;
  }

  const response = await fetch(MCP_URL, {
    method: 'POST',
    headers,
    body: JSON.stringify({ jsonrpc: '2.0', id: nextRequestId++, method, params }),
  });

  if (response.status === 401) {
    throw new Error('401 Unauthorized: Check that ROBITA_API_KEY is valid and not revoked.');
  }
  if (response.status === 403) {
    throw new Error(`403 Forbidden (scope or Enterprise Policy P15): ${await response.text()}`);
  }
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${await response.text()}`);
  }

  const body = await response.json();
  if (body.error) {
    throw new Error(`MCP JSON-RPC error ${JSON.stringify(body.error)}`);
  }
  return body.result ?? {};
}

async function main() {
  // Step 1: Handshake with Robita to confirm protocol version and capabilities.
  const init = await rpc(
    'initialize',
    {
      protocolVersion,
      capabilities: {},
      clientInfo: { name: 'robita-examples-node', version: '1.0.0' },
    },
    false,
  );
  if (typeof init.protocolVersion === 'string' && init.protocolVersion) {
    protocolVersion = init.protocolVersion;
  }
  console.log('Connected to Robita MCP:', JSON.stringify(init.serverInfo ?? {}, null, 2));

  // Step 2: Inspect the tools permitted for this API key.
  const { tools = [] } = await rpc('tools/list');
  console.log(`\nAvailable tools (${tools.length}):`);
  for (const tool of tools) {
    console.log(`  - ${tool.name}: ${tool.title || (tool.description || '').slice(0, 80)}`);
  }

  // Step 3: Optionally invoke a specific tool passed on the CLI.
  const toolToCall = process.argv[2];
  if (toolToCall) {
    const rawArgs = process.argv[3] ? JSON.parse(process.argv[3]) : {};
    console.log(`\nCalling ${toolToCall}...`);
    const result = await rpc('tools/call', { name: toolToCall, arguments: rawArgs });
    console.log(JSON.stringify(result, null, 2));
  }
}

main().catch((err) => {
  console.error(err.message || err);
  process.exit(1);
});
