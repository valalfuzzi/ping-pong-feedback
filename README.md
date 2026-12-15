[Español](README.es.md) · **English**

![Ping Pong](assets/banner-en.png)

# Ping Pong

Your AI asks you on a page, you tap your answers, and they go back to the chat that asked. Nothing to copy or paste.

![The AI opens a page with three questions; the person taps answers, presses Send, a square ball crosses the net and the answers show up in the chat](assets/demo.gif)

*Real run with an invented bakery. The chat on the left is a drawing; the page and the answers are the tool working.*

## The problem it solves

When an AI needs five decisions from you, it sends a long list and you answer "1 yes, 2 the second one, 3 not sure…". A page is easier, but then you have to copy your answers and find which of your open chats asked. Here each page only knows one chat: the one that opened it.

## How to install it

You need Python 3.9 or newer.

**Claude Code**, one command:

```bash
git clone https://github.com/valalfuzzi/ping-pong-feedback ~/.claude/skills/ping-pong
```

Open a new chat and say: *"Use ping-pong to ask me three questions about my project."*

**You'll know it worked when** a page opens in your browser, you press Send, and Claude carries on with your answers.

**Another AI that can run commands on your computer** (Codex, Gemini CLI, Cursor and others): clone the repo anywhere and add this to its instructions file, usually `AGENTS.md`:

```
When you need feedback or decisions from me, read /path/to/ping-pong-feedback/SKILL.md and follow it.
```

**ChatGPT, Claude or Gemini in the browser** can't use it: they can't run commands on your computer.

## It takes your look

The first time, your AI looks for your brand in the project you're working on (your site's colors, your fonts) and dresses the page with it. Three colors are enough. You can also just say: *"Make ping-pong look like my website."*

![The same page in four looks: the default one in light and dark, a bakery in warm orange, and a dark dashboard in green](assets/looks.png)

*The bakery and the dashboard are invented. If it doesn't find your brand, you get the two on top, which are mine.*

## Try it without an AI

```bash
cd ping-pong-feedback
python3 pingpong.py examples/questions.json --keep
```

Answer, press Send, and look at your terminal.

## What it does

- One card per decision, with options to tap and a notes box.
- Tabs, when there are several things to review. A tab can show a web page the AI made, next to its questions.
- It shows which chat the answers go to.
- After you press Send, the page stops existing and the questions file is deleted. `--keep` leaves the file.
- If that chat was closed, it tells you and leaves you a Copy button.
- English and Spanish, light and dark, with your own colors and fonts.

## It's safe because

The page lives on your computer and can't load or send anything over the internet. The one exception is a preview your AI made, which may load its own fonts or images. It has a random address, accepts one answer, and rejects anything that comes from another website. Your answers do reach your AI, the same as if you typed them in the chat, so don't write passwords in it.

<details>
<summary>Technical background</summary>

- **Stack:** two small Python files (standard library only) and one HTML file. Tested on Python 3.9 and 3.14.
- **How it finds the right chat:** it doesn't need to. The chat runs the command and waits; pressing Send makes the command print the answers and exit. Claude Code wakes the chat that started a background command when it ends.
- **Tested with:** Claude Code on macOS. Other AIs should work the same way because they only need to run a command and read its output, but I haven't tested them yet. I haven't tested Windows or Linux either.
- **AIs that cut long commands short:** `--out answers.md` saves the answers to a file, so the command can run on its own and the AI reads the file when you say you're done.
- **Security:** listens on `127.0.0.1` only, random key in the address, checks `Host` and `Origin`, strict content policy, one submission. Previews run in a sandbox and can't send answers.
- **Limitations:** the page only opens on the computer where the AI is running, so not on your phone. With remote machines (SSH, containers, cloud agents) the browser can't reach it.
- **Your look:** saved in `theme.json`, which stays on your computer. Delete it to go back to the default. It only accepts hex colors and font names, and refuses colors that can't be read.
- **Fonts:** Instrument Serif, VT323 and Press Start 2P, under the SIL Open Font License (texts in `fonts/`).
- **Questions and theme format:** in [SKILL.md](SKILL.md).
- **Tests:** `python3 -m unittest discover -s tests`

</details>

## Questions and next steps

- Next: testing it with other AIs. If you try one, open an issue and tell me how it went.
- Shared as-is: if something breaks, open an issue and I'll look when I can.
- Unofficial. Not made by or affiliated with Anthropic, OpenAI or Google.
- MIT license.

## More tools like this

I publish free tools like this one in my newsletter, [Val en Nerd Heart](https://valatnerdheart.substack.com) (in Spanish).

## Who made it

Me, [Valeria Alfuzzi](https://www.valeriaalfuzzi.com), a Notion consultant and AI systems architect at [Nerd Heart](https://nerdheart.net). If you want something like this for your business, or have an idea to make it better, email me at [team@nerdheart.net](mailto:team@nerdheart.net) or visit [valeriaalfuzzi.com](https://www.valeriaalfuzzi.com).
