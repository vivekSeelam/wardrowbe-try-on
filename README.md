# Wardrowbe with virtual try-on

Photograph your clothes, let AI suggest outfits from what you already own, and see an outfit on a photo of you. It runs on your own computer and uses your own Gemini key.

This is an unofficial, customised copy of [Wardrowbe](https://github.com/Anyesh/wardrowbe). It is not made or supported by the Wardrowbe project.

## Set it up

Open Claude Code and send:

> Set up Wardrowbe on my computer. Read SETUP.md at https://github.com/vivekSeelam/wardrowbe-try-on and follow it. Explain each step in simple words and ask me before you install anything.

Prefer to do it yourself? [SETUP.md](SETUP.md) has every command.

## Before you start

- **It runs on your computer.** It works only while the computer is awake and Docker Desktop is open.
- **Try-on costs money.** Expect about 3-4 US cents a picture, paid to Google from your own Gemini credit. The limit starts at 10 pictures a day. Prices can change.
- **What goes to Google:** photos of your clothes when they are recognised, clothing details when outfits are suggested, and your own photo when you make a try-on picture.
- **There is no password.** Keep it on your own devices. Never put it on the public internet.
- **Try-on shows colours and combinations, not fit.** It does not know your sizes. It is for adults, using their own photo.

## What is different from the original

- Virtual try-on, using Gemini to make the picture
- Reachable only from your own computer unless you add private phone access
- A setup guide, scripts that create fresh secrets, and a Gemini key check

## Credits

- **Wardrowbe** was created by Anish S. ([Anyesh](https://github.com/Anyesh/wardrowbe)) and its contributors. The [original README](docs/ORIGINAL-README.md) covers every feature.
- **Virtual try-on** is based on [a proposed addition](https://github.com/Anyesh/wardrowbe/pull/336) by [thisloke](https://github.com/thisloke), adapted here for Gemini.

[MIT License](LICENSE). Provided as is, without warranty.
