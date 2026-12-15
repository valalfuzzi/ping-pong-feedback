---
name: ping-pong
description: Ask the person for feedback, decisions or answers on a local page with options to tap, and get the answers back in this same chat with nothing to paste. Use it when you have two or more questions, want a review of a design or a draft, or need them to choose between options.
---

# Ping Pong

Open a page with your questions. When the person presses Send, the answers come back to
**this** chat, the page stops existing and your questions file is deleted.

## How to use it

1. Write the questions to a new JSON file in a temporary folder. Use the person's language
   (`"lang"`: `en` or `es` sets the buttons; write the questions in any language).
2. Run this **in the background** (in Claude Code, Bash with `run_in_background: true`),
   with the real path of the folder this file is in:
   ```
   python3 <this folder>/pingpong.py /path/to/questions.json
   ```
3. Tell the person in one line that the page is open, then stop. You are notified when the
   command ends. Don't poll.
4. Read the command's output. Exit code 0: the answers are there, carry on with them.
   2: the chat was closed before they answered. 1: the JSON has a problem, named in the error.

If you can't run commands in the background, run it normally with the longest timeout you
have. If that is under ten minutes, start it detached with `--out answers.md`, ask the
person to tell you when they have sent it, then read that file and delete it.

## The questions file

```json
{
  "title": "Three things to decide",
  "intro": "Optional. One or two lines.",
  "chat": "short name of this chat",
  "lang": "en",
  "tabs": [
    {
      "name": "Home page",
      "preview": "mockup.html",
      "cards": [
        {
          "title": "The headline",
          "status": "You decide",
          "text": "What it is and why it matters, in two or three plain sentences.",
          "question": "Which one?",
          "options": ["The short one (my pick)", "The long one"],
          "multi": false,
          "links": [{"label": "See the draft", "url": "https://example.com"}]
        }
      ]
    }
  ]
}
```

- Only `title` is required, on the page and on each card. Every card gets a notes box.
- With a single tab, skip `tabs` and put `cards` at the top level.
- `multi: true` lets them tick several options. No `options`: it's an open question.
- `preview` shows a local HTML file inside the tab; the path is relative to the JSON file.
  Everything in its folder can be loaded by it, so keep it in a folder of its own.
  Previews are never deleted.

## The look: use the person's own

The page should look like it belongs to them. Before the first page, check for `theme.json` in
the folder of this file:

- **It exists:** it's used on its own. Do nothing.
- **It doesn't:** look in the current project for their design: a brand guide or `DESIGN.md`,
  CSS variables, a Tailwind config, the styles of their site. If you find it, write
  `theme.json` with their real values and tell them in one line that the page now uses their
  look. If you find nothing, use the default look; don't invent a brand for them and don't
  stop to ask.
- **This project has a different brand than the saved one:** put the same object in the
  questions file as `"theme"`, for that page only. `"theme": false` gives the default look.

```json
{
  "colors": {"bg": "#fff8f0", "text": "#3b2314", "accent": "#d9480f"},
  "dark": {"bg": "#1f1610", "text": "#f6e9dc", "accent": "#ff9d5c"},
  "fonts": {"title": "Georgia", "body": "Avenir Next", "titleFile": "fonts/brand.woff2"},
  "radius": 16,
  "shadow": "soft"
}
```

- Only `bg`, `text` and `accent` are required, as hex colors. You can also set `surface`
  (cards), `border`, `header` (top of each card), `bar` (bottom bar) and `button`.
- `dark` is for when their computer is in dark mode. Leave it out if they have no dark look.
- `fonts` are names of fonts installed on their computer. For any other font, give a local
  file with `titleFile` or `bodyFile` (path relative to the JSON). Nothing loads from the internet.
- `radius` is 0 to 40. `shadow` is `none`, `soft` or `hard`.
- If text would be hard to read, the command stops and says which color to change.

## Write it so it's easy to answer

- One card per decision. Plain words, no jargon the person hasn't used.
- Give options whenever you can, with your recommendation first.
- Several things to review: one page with tabs, never several pages.
- An unanswered card comes back as "(no answer)". That is not a yes.
