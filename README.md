# Rick Testing

Click testing, as if you're Rick.

Rick is in his forties. He sold cars for twenty years. He is not a computer person, it's evening, he's a little tired, and he's doing this one-handed with a coffee. He walks through your website, says what he thinks, and tells you when something is weird.

Rick is an AI agent. What makes him useful is that he **can't** use a website like an AI agent. Normally an agent reads the whole page at once, including the code, and never misses a thing. Rick gets one blurry picture, one hand, and one idea at a time.

![What Rick sees: a page that is sharp at his mouse and gets blurrier further away, with three small pictures of the moments after his click](docs/what-rick-sees.png)

*What Rick gets back after one click on a made-up bike shop. The page is sharp at his mouse and gets blurrier the further away it is. To read the total on the right, he has to go over there. The three small pictures are the moments right after the click. Look at the first one: "Sold out!" flashed by and was gone. The finished page looks perfectly fine. A Rick who knew nothing about it said:*

> "for a split second it said sold out on the city bike right after I clicked, then it went away and let me reserve it anyway. that was strange"

## Why it works

Telling an agent "act like a normal person" isn't enough. It still sees everything. So the limits are in the tool, and the personality is in the brief. You need both.

| Limit | Why |
|---|---|
| **Blurry eyes.** Every picture is sharp at the mouse, and blurrier the further away it gets. | He looks where a person looks, and he misses what a person misses. |
| **Leaning in.** `read` shows one small spot up close, twice per look at most. | He only reads the small print when he cares, which is mostly when it's money. |
| **Quick moments.** After most actions he gets up to three small pictures with a label: right after, a second later, three seconds later. | He can see a flash, a jump or a wrong number that fixes itself. A normal screenshot never shows those. |
| **Say it first.** A click is refused until he says what he's doing and what he expects. | "I thought I'd get the price, and I got a form" is the most useful thing he can tell you. |
| **One hand.** One action, then look again. | He can't plan five steps ahead. |
| **One idea at a time.** `next` gives him one story card. He can't see the rest. | He doesn't know where it's going, so he doesn't steer toward it. |
| **A life around the site.** He has a phone, an inbox, and can snap a photo of the screen to compare later. | Half of what goes wrong is in the text or the mail, or doesn't match what he saw before. |
| **`weird` and `stuck`.** One word keeps the moment. He never has to explain it. | "What was that?" is a perfectly good remark. |
| **He knows nothing.** Brand-new agent, empty folder, no code, no notes, no hint of what you changed. | If he knows what you're worried about, he'll find it, and only that. |

## How it goes

This is what we did, step by step.

1. **One agent is the director.** It knows the product. It sets everything up and then keeps quiet.
2. **It starts a brand-new agent**: a new thread in an empty folder, not a helper of its own. A helper started inside your project can pick up the project's notes. We used Claude Sonnet at low effort.
3. **The only message that agent gets is the brief**: [`visits/1-new-customer/BRIEF.txt`](visits/1-new-customer/BRIEF.txt). That is Rick: who he is, how he looks at a screen, how he talks.
4. **The folder holds one command, [`./me`](me).** Rick types, for example:
   ```
   ./me click 175 355 "I'd reserve this one, I expect it asks my size"
   ```
5. **`./me` passes that on to [`server.py`](server.py)**, which runs on your computer. The server moves the mouse and clicks in a real browser, takes the pictures, blurs them, writes down what Rick said and what it showed him, and answers with one picture. No other agent is involved in that.
6. **Rick opens the picture, says something, and does the next thing.** When he's done with an idea he runs `./me next` and gets the next [story card](visits/1-new-customer/cards.json).
7. **A second visit.** Another brand-new Rick, in the same browser, so the site has seen him before. A lot goes wrong only when people come back.
8. **The director sorts the remarks**: really broken, already known, or just Rick. Then it plays each real one again by hand before anybody fixes anything.

Our visits took 14 to 23 minutes and gave 11 to 25 odd moments each. Many of those were repeats, or weren't faults at all. Two Ricks on the same route don't find the same things, so send more than one.

## Try it

You need [agent-browser](https://github.com/vercel-labs/agent-browser), ffmpeg, poppler, Node 22 or newer, Python 3.9 or newer, and an agent that can run a command and look at a picture. On a Mac:

```
npm install -g agent-browser && agent-browser install
brew install ffmpeg poppler
npm install --prefix voice
```

The last line is Rick's voice, for the film. It's [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), a free, open model that runs on your computer, so nothing he says is sent anywhere. It takes about 700 MB. Skip it, and he uses the Mac's own robot voice. On other computers his films are then silent, with his words on the screen.

> **Only send Rick to a site that is yours, or that you may test.** He fills in forms, books, orders and submits for real. Use a test copy when you can, and a throwaway name, email and phone number.

**1. Your settings.** `cp settings.example.json settings.json`, then fill in the site and the shopper.

**2. Your story.** The brief and the cards in `visits/` are the ones we used, for a car dealer's website with a shopping assistant. For your own site, copy a visit and change it (see below).

**3. Open the site and start the film.**

```
./start.sh visits/1-new-customer monday-1 monday
```

**4. Send in Rick.** `start.sh` prints this command with the right paths filled in. It lets him use `./me` and look at pictures in his own folder, and nothing outside it:

```
cd /tmp/rick-rooms/monday-1 && claude -p --model sonnet --effort low --restricted --strict-mcp-config \
  --tools Bash,Read --allowedTools 'Bash(./me *)' < <this repo>/runs/monday-1/BRIEF.txt
```

With another agent: open a new session in that folder and paste the brief as the first and only message.

**5. Watch, and say nothing.** `./show.py monday-1` prints what he did and said so far.

**6. Finish.** `./stop.sh monday-1` ends the film and lists the odd moments. `./film.py monday-1` makes the film (see below).

**7. Let him come back**, in the same browser:

```
./start.sh visits/2-coming-back monday-2 monday
```

### Or let your agent do it

Give your coding agent this repository and say:

> Read the README. You are the director. Ask me what the site is, who the customer is and what they came to do. Write the brief and the cards, show them to me, then send in Rick. Don't help him, and don't tell him what we changed. When he's done, sort what he said.

## Writing your own visit

**The brief.** Keep Rick. Change three things: his job (someone who knows your kind of customer), his details (such as the zip code), and the one thing he must not do. For us that was a credit check. Keep "HOW YOU USE A SCREEN" and "HOW YOU TALK" as they are. That is where he comes from.

**The cards.** Each card is something a person feels like doing.

- Say what he wants, not where to click. "Find out what this car really costs you", not "open the price panel".
- Never hint at a fault. "See if the numbers go the way you'd think" is fine. "Check that the total is right" is not.
- Give him a life. "You changed your mind." "You just graduated." "Read it the way you'd read any email from a dealer."
- Let him go back on things: take something out, put it back, sign out, look at what's left.
- Ten to fourteen cards is a good visit.

## His phone and his inbox

**On a copy of your site**, nothing needs to be sent. Let the copy write each text and mail into a folder instead:

```
outbox/0001/message.json   {"kind": "text", "words": "Your quote is ready: https://..."}
outbox/0002/message.json   {"kind": "mail", "from": "The shop", "subject": "Your quote", "words": "..."}
outbox/0002/letter.html    the mail as it looks (optional)
outbox/0002/quote.pdf      anything attached (optional)
```

If one sign-in code always works on your copy, put it in `settings.json` as `code`. Leave `code` empty, and he takes it from the newest text.

**On a real site**, set `"phone_and_mail": "live"`. Texts come from a Twilio number (put `TWILIO_ACCOUNT_SID`, `TWILIO_API_KEY_SID` and `TWILIO_API_KEY_SECRET` in your environment). Mail comes from Gmail through the [`gog`](https://github.com/openclaw/gogcli) command. Both only read.

No phone or mail in your story? Leave it all as it is. They just stay empty.

## The film

`./film.py monday-1` cuts the visit to the moments he talks, with his words under the picture, and he reads them out loud.

- **You see what he's talking about.** Nobody has to guess, because the log says exactly what he was handed before he spoke. If that was a text, you see his phone. If it was a mail, you see the mail and what was attached. If he leaned in, you see the small print.
- **Odd moments play again, slowly.** After that you get the quick moments beside the finished page, with a red frame around the ones that were different.
- **Each odd moment is also its own short clip**, in `runs/monday-1/odd/`. That's what you drop into a ticket or a chat.

## Good to know

- Rick types "my email" or "my phone" and the tool fills in the real one. It does appear on his screen after that, like for anybody. So it's also in the pictures and the film.
- A code in a text shows as dots in the log and the film. Rick is told he can read it.
- Everything from a visit is in `runs/`, which git ignores. Look at a film before you share it.
- He isn't a real person. He finds the flash, the wrong total and the button that does nothing. He doesn't tell you whether real people will like it.

## What's here

| File | What it does |
|---|---|
| `visits/` | Rick's briefs and story cards, for a first visit and for coming back |
| `me` | the one command he has |
| `server.py` | his eyes and hands |
| `phone_and_mail.py` | his texts and his mail |
| `wheel.mjs` | scrolls whatever is under his mouse |
| `start.sh`, `stop.sh` | begin and end a visit |
| `show.py`, `film.py` | read it back, and watch it back |
| `labels.png` | the words above the quick moments |
| `voice/` | how he sounds in the film |
