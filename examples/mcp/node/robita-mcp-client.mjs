#!/usr/bin/env node
/**
 * A small client for Robita's MCP server. Node.js 20 or newer, no packages.
 *
 *   export ROBITA_API_KEY="rbk_..."
 *   node robita-mcp-client.mjs                                     which tools may this key use?
 *   node robita-mcp-client.mjs robita_whoami                       call one tool
 *   node robita-mcp-client.mjs drive_search '{"query": "offer"}'   call a tool with arguments
 */

const URL = process.env.ROBITA_MCP_URL || 'https://chat.robita.tech/api/v1/mcp';
const VERSION = '2026-07-28';
let count = 0;

/** One request. There is no session and no handshake: each request stands alone. */
async function request(method, params = {}) {
  const headers = {
    Authorization: `Bearer ${process.env.ROBITA_API_KEY}`,
    'Content-Type': 'application/json',
    Accept: 'application/json, text/event-stream',
    'MCP-Protocol-Version': VERSION,
    'Mcp-Method': method,
  };
  if (method === 'tools/call') headers['Mcp-Name'] = params.name;
  const payload = JSON.stringify({
    jsonrpc: '2.0',
    id: ++count,
    method,
    params: {
      ...params,
      _meta: {
        'io.modelcontextprotocol/protocolVersion': VERSION,
        'io.modelcontextprotocol/clientCapabilities': {},
      },
    },
  });
  let response;
  for (let attempt = 0; attempt < 6; attempt++) {
    response = await fetch(URL, { method: 'POST', headers, body: payload });
    if (response.status !== 429) break; // 429: too many calls at once, nothing was done
    const wait = Number(response.headers.get('Retry-After')) || 2 ** attempt;
    await new Promise((resolve) => setTimeout(resolve, Math.min(wait, 30) * 1000));
  }
  if (response.status === 401) throw new Error('The key is wrong, expired or revoked. Make a new one in Robita.');
  const text = await response.text();
  let body = {};
  try {
    body = JSON.parse(text);
  } catch {
    // not JSON: the text below says what came back
  }
  if (!body.result) throw new Error(`HTTP ${response.status}: ${JSON.stringify(body.error) || text.slice(0, 300)}`);
  return body.result;
}

async function main() {
  if (!process.env.ROBITA_API_KEY) throw new Error('Set ROBITA_API_KEY first. See docs/MCP_TUTORIAL.md.');
  const [name, args = '{}'] = process.argv.slice(2);
  if (name) {
    const result = await request('tools/call', { name, arguments: JSON.parse(args) });
    const text = (result.content || []).filter((part) => part.type === 'text').map((part) => part.text).join('\n');
    if (result.isError) throw new Error(text || 'The tool failed.');
    console.log(result.structuredContent ? JSON.stringify(result.structuredContent, null, 2) : text);
    return;
  }
  let cursor;
  do {
    const page = await request('tools/list', cursor ? { cursor } : {});
    for (const tool of page.tools) console.log(`${tool.name.padEnd(32)} ${tool.title || ''}`);
    cursor = page.nextCursor;
  } while (cursor);
}

main().catch((error) => {
  console.error(`error: ${error.message}`);
  process.exitCode = 1;
});
