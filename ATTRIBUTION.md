# Attribution & Third-Party Licenses

PRGuard builds on open-source software and the official AgntID SDK. All original copyright notices and license terms are preserved below.

## Official AgntID Repositories

### `agntid-sdk` (`AGNTID-AI/agntid-python`, v0.2.0)
- **Repository**: https://github.com/AGNTID-AI/agntid-python
- **License**: MIT License
- **Copyright**: Copyright (c) 2025-2026 AgntID.ai
- **Usage in PRGuard**: Used directly via `agntid.AgntidMCPClient`, `agntid.wrap_client`, `agntid.create_task`, `agntid.send_task_open_details`, `agntid.send_task_close`, `agntid.get_tools_list`, `agntid.get_last_denial`, `agntid.format_denial`, and `agntid.denial` (`is_denial_error`, `parse_denial_from_exception`).

```text
MIT License

Copyright (c) 2025-2026 AgntID.ai

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### `agntid-hackathon` (`AGNTID-AI/agntid-hackathon`)
- **Repository**: https://github.com/AGNTID-AI/agntid-hackathon
- **Usage in PRGuard**: Consulted for official AgntID Agent Security Challenge structure, rules, and deadline metadata.

## Open-Source Dependencies

| Package | License | Purpose |
| --- | --- | --- |
| FastMCP (`fastmcp`) | Apache-2.0 | MCP tool server (`backend/tools/mcp_server.py`) |
| Model Context Protocol Python SDK (`mcp`) | MIT | MCP wire types & transport |
| FastAPI (`fastapi`) | MIT | Backend REST API server |
| Pydantic (`pydantic`) | MIT | Request/response schema validation |
| HTTPX (`httpx`) | BSD-3-Clause | Async HTTP client for optional GitHub/LLM APIs & tests |
| Uvicorn (`uvicorn`) | BSD-3-Clause | ASGI server |
| Pytest (`pytest`, `pytest-asyncio`) | MIT / Apache-2.0 | Automated unit and integration test suite |
| React & React DOM | MIT | Dashboard UI |
| React Router DOM | MIT | Multi-page dashboard routing |
| Vite | MIT | Frontend build tool & dev proxy |
| Tailwind CSS | MIT | Dark developer-tool styling |
| Vitest | MIT | Frontend unit test runner |
