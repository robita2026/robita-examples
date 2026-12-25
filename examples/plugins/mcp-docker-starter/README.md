# Stock levels: your own tool server

Lets people ask "How many P-100 are left?" in a chat. The numbers are made up: replace `stock_level()` in `docker/mcp_server.py` with your own system.

```bash
python docker/mcp_server.py          # try it on http://127.0.0.1:8787
curl -s http://127.0.0.1:8787/mcp -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"stock_level","arguments":{"article":"P-100"}}}'
```

To use it from Robita, it must run behind https: [Plugins, part 4](../../../docs/PLUGIN_DEVELOPMENT.md#4-your-own-tool-server).
