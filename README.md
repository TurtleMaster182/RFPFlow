# RFPFlow

A ROSDC request-for-proposal reading guide, not a design solver. English only. Public PDF conversion and shared RFP activation; anonymous browser-specific chat history persists in PostgreSQL.

## Deploy on Render

1. Create a Gemini API key at https://aistudio.google.com/apikey (do not commit it).
2. In Render, create a Blueprint from this repository's render.yaml. It provisions a web service and PostgreSQL database on paid plans; check prices before deploying.
3. Enter GEMINI_API_KEY when prompted. The default GEMINI_MODEL is gemini-3.8-flash; change it if your project does not support that model.
4. Open the service URL, visit /RFP.html, convert an authorized PDF, review the Markdown against the original and activate it. Open / to chat.

## Local development

Python 3.12 and a PostgreSQL database are required. Install with `pip install -r requirements.txt`. Set DATABASE_URL (PostgreSQL connection string), GEMINI_API_KEY and optionally GEMINI_MODEL in your shell. Run `uvicorn app:app --reload`. Visit http://localhost:8000. Set COOKIE_SECURE=1 when serving HTTPS (Render sets it automatically). No API key goes into HTML.

## Design

- Gemini receives individual PDF pages (including diagrams and scans) for Markdown extraction. Page markers are assigned by the server, not the model. Review the extracted text; OCR and diagrams can be wrong.
- The chatbot reads the entire active Markdown, within configured limits, and recent messages. It is instructed to cite PDF pages, distinguish mandatory requirements from ambiguity and decline design solutions. Missing permissions are not inferred: ask mentors. AI citations and answers still need checking against the official RFP.
- A new activation replaces the shared document for everyone. Existing chats are retained but are read-only if their RFP version is superseded. There is deliberately no admin gate. Anyone may replace the RFP; it is not an authoritative or tamper-proof competition service.
- Anonymous sessions use random HttpOnly cookies; chat queries are scoped to their session. Clearing cookies loses access to past chats. The database retains history until chats are deleted or the operator removes it. No account or cross-device recovery.
- Uploads and messages are bounded, with global and per-session daily API request quotas stored in PostgreSQL. These are abuse mitigations, not a monetary cap; configure Google Cloud quotas and billing controls separately. Public users can exhaust the shared quota or replace documents. Do not upload confidential material: PDFs and questions are sent to Gemini; activated Markdown is public.
- Defaults: 10 MB PDF, 20 pages, 120,000 Markdown characters, 30 questions/session/day, 200 globally/day, 2 conversions/session/day, 80 converted pages globally/day. Environment settings can lower quotas. No external web search or design tools are enabled for the chatbot.

## Status

Initial implementation. Live Gemini and PostgreSQL integration requires your credentials and a deployed database. No official RFP is bundled.
