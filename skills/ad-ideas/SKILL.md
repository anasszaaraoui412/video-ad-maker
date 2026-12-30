---
name: ad-ideas
description: Get quick hook and angle ideas for a video ad from free AI services, without using up the user's own plan.
---

# Ad ideas

The user describes a product, or an ad folder here has a `plan.json` to read it from. If neither says what the product is, ask.

Run `python <skill>/../ad/scripts/ad.py ask "PROMPT"`, where `<skill>` is this file's folder. If `python` is not found, use `python3`. In the prompt, give the product, audience and language, and ask for 10 different opening lines of at most 10 words, each with what we see on screen. These services may store what they receive: leave out personal data and unreleased product details.

Drop anything that invents a fact, a result, a price or a review. Show the best 5, numbered, each with one line on why it would stop someone scrolling. End with: "Reply with a number and I'll turn it into an ad." When they do, follow the `ad` skill with that hook.

If no free service answers, write the ideas yourself and say so.
