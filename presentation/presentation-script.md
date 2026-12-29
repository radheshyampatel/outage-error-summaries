# Presentation script: Outage pager

Slides: [outage-pager-slides.pdf](outage-pager-slides.pdf)

**How to use this:** read the quoted lines aloud. Lines marked *Do* are for you only. If you get lost, say the **bold** line and move on.

## Slide 1: Page the right team, fast

> Hello, I'm Radheshyam. When a ride app has an outage, one question matters first: **who do we wake up?**
>
> I built a small tool that answers it. This card is a real result, for an outage in Chicago.

## Slide 2: During an outage, riders can't get a ride

> A rider opens the app and can't get a ride. Behind that screen, services depend on each other, like a chain. When one breaks, the others start failing too.
>
> In this log, six services failed and logged 131 real errors. But we need to choose one team to wake first.
>
> **If we page the loudest service, we lose at least 3 minutes 20 seconds.** Handover time comes on top of that. I haven't measured it, because the log doesn't show it.

## Slide 3: The loudest service wasn't the first to fail

*Do: point to the long bar, then the orange bar.*

> Here's the trap. dispatch-matching has the most errors, 46. So it looks guilty.
>
> But look at the times. eta-routing failed first, 3 minutes 20 seconds earlier.
>
> **dispatch-matching was the loudest, but it was a victim.**

## Slide 4: The tools I used

> I kept the tools simple. Claude Code wrote and tested the code from my prompts and rules. Python runs it. A free AI model on OpenRouter gives a second opinion. GitHub holds everything.
>
> **The rule makes the decision, not the AI.**

## Slide 5: Error summaries

> First, I built the error summaries. The log has 179 lines, but 48 are only warnings or information. I remove those before counting.
>
> That leaves 131 real errors, in six clear rows. **The first service to fail is at the top.**

## Slide 6: The cause finder

*Do: point to the orange dot on the left, then the group on the right.*

> Each dot is a service's first real error. eta-routing is alone on the left. The other five fail more than three minutes later, all within 40 seconds of each other.
>
> So my rule is simple: **the service that failed first is the most likely cause.** I say "most likely" because a log can't prove it.
>
> maps-geocode did give early warnings. I show them as a clue, but I don't blame it, because a warning isn't a failure.

## Slide 7: The pager script

> The pager script turns the cause into one page. It finds the service, looks up its team, and gives a name to call. Here, that's Tomas Lindqvist in Maps & ETA.
>
> If it doesn't know a service, it goes to Platform Reliability. **And it waits 40 seconds at most for the AI, so the AI can't block a page.**

## Slide 8: The web page

> The web page does the same thing in one click. I choose an outage, click Run, and the first thing I see is who to page. **It took 1.08 seconds.**
>
> The AI model was busy, so it says "No answer". The page still worked.

*Do, if you're showing it live: open http://127.0.0.1:8000, choose OUT-01 and click Run. If it doesn't work, stay on this slide and use the screenshot.*

## Slide 9: Results

> On OUT-01, the page reaches the right team, blames no victim, and takes about a second.
>
> **But that's one outage, not six.** The log I was given only has OUT-01. I also tried five practice outages. The rule worked each time, but I made that data up, so I don't count it as proof.
>
> To finish, I need the full log, a contact for Platform Reliability, a working AI reply, and a test on Python 3.11.

## Slide 10: What building it taught me

> I learned four things. Clean the data before you count. Don't depend on the AI. Say what you don't know.
>
> And the most important one: **first beats loudest.** Find the service that failed first, and you can wake the right team fast.
>
> Thank you. I'm happy to take questions.

---

## Questions Jay may ask

**Where is the API key read, and where does the model id come from?**
> The key is read in one place, `outage_pager/config.py`, from the `OPENROUTER_API_KEY` environment variable. The model id comes from `settings.json`, or from `OPENROUTER_MODEL` if that's set.

**Does the web page use the same code as the script?**
> Yes. Both use the `outage_pager` package. There's no second copy of the rule.

**Which service failed first, and what is its upstream service?**
> eta-routing, at 18:02:11. 17 of its 28 errors point to maps-geocode. But maps-geocode had its first real error later, at 18:05:44.

**What changed because of the brief?**
> I matched the team map to the brief, and added the city and the on-call contact. I kept the rule that picks the first service to fail.

**How much time does this save?**
> The log shows a head start of 3 minutes 20 seconds. I tested on a saved log, not a live outage, so I can't say that time has been saved yet.

## Before you start

- Load your key, then start the web page: `python3 -m outage_pager.web`
- Try OUT-01 once before people join.
- Don't show your `.env` file or your key on screen.
