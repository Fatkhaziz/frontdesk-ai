# Conversational shopping chat

The customer chat sends `conversational: true` to the existing assistant route. It uses a plain JSON answer and conversation history rather than the older exact numeric/prose validator. Subjective recommendations and general automotive knowledge are model advice, not a guarantee that every statement was verified. The system instruction distinguishes general knowledge from the supplied published inventory.

Business selection, publication freshness, credentials, spending reservations, privacy filtering and request evidence remain enforced server-side. Hard filter updates are applied only from explicit user changes. The separate comparison tool continues to compute published facts without inference. Existing strict-mode API callers remain compatible.

Web search is NOT enabled by this change. The current provider call uses Chat Completions without tools. xAI documents server-side web search on the Responses API, with tool invocation charges in addition to tokens. Switching that integration requires model compatibility and spending-accounting verification. The prompt explicitly forbids claiming a search occurred.

Tests use mocked completions, including varied preference questions and follow-up transport. They do not establish live model quality. No live credentials or local Mac server were available in the repair workspace.
