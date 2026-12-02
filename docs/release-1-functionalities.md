# Fall Release 1 functionality list

Updated December 1, 2026. Fall focuses on the dealership workflow discussed with Dr. Matovu. The complete final scope remains a platform for a dealership, salon and photography studio. The 20 percent milestone describes a working project slice rather than a percentage calculated from test counts.

| Function | Current implementation | What the presentation should show |
| --- | --- | --- |
| Customer dealership directory | `/` lists dealership profiles or inventory that are published. Each card links to its own storefront. | Browse, compare and personalize at one dealership, return via **All dealerships**, and repeat at the second. |
| Owner sign-in and business access | Supabase Auth verification, active membership and owner checks on protected operations | Sign in privately, then trace `identity` and `owner` in `backend/main.py`. Password hash location is `auth.users.encrypted_password`; membership is separate authorization. |
| Inventory preparation | Private vehicle facts, optional Grok description generation and saved revision | Open the vehicle editor and explain which data are private. AI drafting is a separate explicit request. |
| Review and publication | Owner review publishes an exact saved snapshot; later private edits preserve the public version | Compare saved and published revisions in `public.listings`. |
| AI-suggested owner questions | Grok suggests likely buyer questions from published business context | Generate new questions, then provide an actual owner answer or mark a question for staff. Suggestions do not become approved answers automatically. |
| Approved FAQ publication | Private question cards, owner approval and published answers or deliberate staff referrals | Save, review and publish an answer; show it in the customer FAQs and `public.dealer_knowledge`. |
| Vehicle comparison | Two or three selected published vehicles, specifications, missing-value handling and server-calculated differences | Select vehicles and check the comparison against published database fields. Comparison itself uses no inference. |
| Live AI shopping chat | One actual Grok completion per explicit send, current message, recent dialogue, selected IDs and preferences | Type a new request, read the real reply, answer its follow-up and change the budget. Latest real acceptance remains a presentation gate. |
| Personalized explanation | Explicit budget, seats, mileage, features and priorities; server checks hard requirements and source scope | Show an interpreted preference and why the options do or do not fit. Unknown safety/history/fees or market value require more evidence. |
| Grounded response delivery | Per-paragraph source checks and exact published values; verified wording can remain when other wording fails | Explain `backend/shopping_delivery.py`. `accepted_with_limits` means omitted wording, while a fully invalid response fails clearly. |
| Staff follow-up | Separate consented inquiry with selected vehicles and preferences; owner status updates | Submit a test request, open the owner inbox, change its status and refresh. Persistence is distinct from email or SMS delivery. |
| Request traceability | Safe metadata linking application request, AI task, provider response, usage, latency and published sources | Open Request log, then match the request ID in Supabase `assistant_runs` joined to `ai_tasks` and point to the HTTPS request in `provider_call`. |
| Usage protection | Shared conservative preparation/presentation ledger and preserved historical counter | Explain the allowance without presenting it as the provider's authoritative balance. No automatic retry or top-up. |

The current user interface contains no saved-answer replay. Conversation state remains in the open customer page and clears on refresh. The database stores safe request evidence and explicitly submitted inquiries, not ordinary chat history.

Spring work includes platform administration, four roles and departments, complete multi-business onboarding, resource bookings, voice reception, reminders, subscription sandbox and the full dealership operations. See the [complete requirements](requirements.md) and [report](FrontDesk_AI_Team_Project_Report.pdf).
