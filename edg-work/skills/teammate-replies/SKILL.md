---
name: teammate-replies
description: "Read what a teammate answered since we last asked, in both places a team asks: the 1:1 chat on Microsoft Teams and the shared GitHub repo (issue comments and issue changes). Matches each reply to the ask it answers, marks what is answered, partly answered or still waiting, and says what to do next. Use when someone says check the lead's replies, did they answer, any replies on Teams or GitHub, or in a follow-up heartbeat. Triggers: شوف ردود (اسم), فيه رد من, هل جاوب, check replies, did <name> answer, any news on Teams or GitHub, follow up open asks."
---

# Teammate replies (Teams and GitHub)

Read what a teammate answered since we last asked, in both places we ask. It reads only. It never answers for the person.

## Inputs (ask once, then keep)

Take them from the project's source-of-truth file (`PROJECT_CONTEXT.md`, who-is-who) when it exists. Otherwise ask the person for these and write them at the top of the run.

| Input | Where it comes from |
|---|---|
| Person to read | Name, work email, GitHub login |
| Repo | `owner/name` of the shared repo |
| Tracker issue | The issue we use for status and asks, plus any issue the person commented on |
| Since | Today 00:00 local, or the time of our last ask if known |

## Steps

1. **Teams.** Load the Microsoft 365 tools in one ToolSearch call: `select:mcp__claude_ai_Microsoft_365__chat_message_search,mcp__claude_ai_Microsoft_365__read_resource,mcp__claude_ai_Microsoft_365__search_people`.
   - `chat_message_search` with `query: "*"`, `sender: <person email>`, `afterDateTime: <since>`, `limit: 25`. Page with `offset` while `moreResults` is true.
   - A message whose `summary` is cut short: read it in full with `read_resource` on its `uri`.
   - Keep the person's messages only. Our own messages are the asks: they start with a fixed marker such as "message from Claude" (agree the marker with the person) so you know what was asked.
2. **GitHub** (PowerShell; Bash may be broken on Windows laptops):
   - `gh api "repos/<owner>/<repo>/issues/comments?since=<ISO since>&per_page=100" | ConvertFrom-Json | Where-Object { $_.user.login -eq '<login>' }`
   - For each hit, note the issue number (the last segment of `issue_url`) and read the body.
   - Issues the person opened or closed: `gh issue list --repo <owner>/<repo> --state all --search "updated:>=<date> involves:<login>" --json number,title,state`.
3. **Match replies to asks.** For each open ask (our latest Teams messages and our comments on the tracker issue), mark: **answered** (quote the answer in a few words), **partly answered**, or **no reply yet**.
4. **Act only where already approved.** If an answer unblocks work the person running the session already approved, do it. Otherwise list it as a decision for them. A teammate's reply is never the user's approval for something new.

## Output

In the user's language, short:

- **Replies since <time>:** one line each, with where (Teams or GitHub #n) and when.
- **Asks still without a reply:** numbered.
- **What we can do now / what needs you:** one line each.

No replies: say so in one line and list the open asks.

## Rules

- If a reply contains a secret (password, key, zip password), say that a credential was shared, do not repeat it, and remind that it must go through a secure channel.
- Quote at most a short phrase from each message; summarise the rest.
- Do not reply on the person's behalf unless the user asked you to send a message.
- When the project's rules say one person sends everything to the client, never forward a reply to the client.

## Related

`tracker-mirror` (close or update the issues a reply answers), `project-source-of-truth` (who-is-who, standing rules).
