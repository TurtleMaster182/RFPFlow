# RFPFlow

A ROSDC request-for-proposal reading guide, not a design solver. English only. Public PDF conversion and shared RFP activation; anonymous browser-specific chat history persists in PostgreSQL.

## Deploy on Vercel (Hobby) with Neon

For a personal, non-commercial project, select Vercel Hobby and Neon Free. Stay within provider quotas; this is not a guaranteed zero-cost service if paid plans or billing are enabled.

1. Create a free PostgreSQL project at https://console.neon.tech/. In Connect, enable connection pooling and copy the connection string (including sslmode=require). Never publish it.
2. Create a Gemini API key at https://aistudio.google.com/apikey.
3. At https://vercel.com/new import TurtleMaster182/RFPFlow. Select FastAPI (or use automatic detection), root directory ./, and keep the standard build settings.
4. Add DATABASE_URL (the pooled Neon connection string) and GEMINI_API_KEY as environment variables for Production. PDF conversion defaults to `gemini-3.5-flash-lite` and chat defaults to `gemini-3.8-flash`. Set GEMINI_MODEL only to override both with a model that supports PDFs and text.
5. Deploy. The database tables are initialized automatically at startup. Visit your deployment URL and /RFP.html to convert and activate a permitted RFP.
6. Verify a chat, refresh, open it again, and test a separate browser to check session isolation.

Vercel serves the two pages and CSS from public/. The browser uses pinned pdf-lib 1.17.1 from jsDelivr to split PDFs locally and sends one single-page PDF per API request. This stays below the normal 4.5 MB request limit. No file is sent directly to the CDN. Each page must be at most 4 MB after extraction; compress oversized scanned pages first. The converter shows progress; keep the browser open until it finishes. Incomplete jobs and unused drafts are purged after one day on subsequent conversion starts. The Vercel function timeout is configured for individual requests.

## Interrupted conversions

RFPFlow retries temporary Gemini server and connection failures up to twice. If a conversion still stops, select the same PDF in the same browser and click **Convert to Markdown** again within 24 hours of starting. Confirm the resume prompt only for the exact same document. RFPFlow matches the filename and page count in your browser session and keeps previously extracted pages.

Resuming uses no additional conversion start. Each manual page submission counts toward the daily page limit, including failed submissions. Automatic retries share the same page submission but can count separately toward Gemini usage.

## Local development

Python 3.12 and a PostgreSQL database are required. Install with `pip install -r requirements.txt`. Set DATABASE_URL (PostgreSQL connection string), GEMINI_API_KEY and optionally GEMINI_MODEL in your shell. Run `uvicorn app:app --reload`. Visit http://localhost:8000. Set COOKIE_SECURE=1 when serving HTTPS outside Vercel (automatically enabled on Vercel). No API key goes into HTML.

Run `python -m unittest discover -s tests` to test Gemini responses and conversion retries without live credentials.

## Design

- Gemini receives individual PDF pages (including diagrams and scans) for Markdown extraction. Page markers are assigned by the server, not the model. Review the extracted text; OCR and diagrams can be wrong.
- The chatbot reads the entire active Markdown, within configured limits, and recent messages. It is instructed to cite PDF pages, distinguish mandatory requirements from ambiguity and decline design solutions. Missing permissions are not inferred: ask mentors. AI citations and answers still need checking against the official RFP.
- A new activation replaces the shared document for everyone. Existing chats are retained but are read-only if their RFP version is superseded. There is deliberately no admin gate. Anyone may replace the RFP; it is not an authoritative or tamper-proof competition service.
- Anonymous sessions use random HttpOnly cookies; chat queries are scoped to their session. Clearing cookies loses access to past chats. The database retains history until chats are deleted or the operator removes it. No account or cross-device recovery.
- Uploads and messages are bounded, with global and per-session daily API request quotas stored in PostgreSQL. These are abuse mitigations, not a monetary cap; configure Google Cloud quotas and billing controls separately. Public users can exhaust the shared quota or replace documents. Do not upload confidential material: PDFs and questions are sent to Gemini; activated Markdown is public.
- Defaults: 10 MB PDF, 20 pages, 4 MB per extracted page, 120,000 Markdown characters, 30 questions/session/day, 200 globally/day, 2 conversions/session/day, 80 converted pages globally/day. The server enforces these quotas in PostgreSQL. Adjust the quota calls in app.py if necessary. No external web search or design tools are enabled for the chatbot.

## Status

Initial implementation. Live Gemini and PostgreSQL integration requires your credentials and a deployed database. No official RFP is bundled.
