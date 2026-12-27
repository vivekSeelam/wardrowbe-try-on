# Setup guide

Written for Claude Code to follow with the person whose computer this is. A person can follow it too.

## How to work

- The person may not know what Docker, a repository or a terminal is. Use plain words, do one step at a time and say what each step is for.
- Start by telling them what will be installed, what it costs and what is sent to Google (see README.md). Continue only if they are happy with that.
- Ask before installing any program. Let them accept licence terms and sign in to accounts themselves.
- **Never ask for the Gemini key in chat, and never print `.env`.** They paste the key into the file themselves.
- **Keep the app private.** The login has no password. Do not change `127.0.0.1` to `0.0.0.0`, open router ports, use Tailscale Funnel or a public tunnel, or put this on a public server.
- If Wardrowbe is already on this computer (containers named `wardrobe-*`), stop and ask. Do not replace it or delete its data.
- Never run `docker compose down -v` or delete Docker volumes. That erases their clothes and photos.
- Report what you actually checked. If something fails, say so.

## 1. Check the computer

- Windows 10/11, a Mac or Linux. Tested on Windows 11 with 16 GB of memory. Other systems should work but are untested.
- About 15 GB of free disk space. 8 GB of memory is a sensible minimum, though it has not been tested.
- Ports 3000 and 8000 should be free. If not, use other ports in step 4.

## 2. Install Docker Desktop

Check first with `docker compose version` (2.24 or newer is needed). If Docker is missing:

- Windows: `winget install -e --id Docker.DockerDesktop`
- Mac: `brew install --cask docker`, or download it from https://www.docker.com/products/docker-desktop/
- Linux: follow https://docs.docker.com/engine/install/

On Windows, a restart may be needed, and Docker may ask to install or update WSL. Tell them to save their work before restarting, and to come back to this conversation afterwards. They must open Docker Desktop once and accept its terms. Continue when `docker info` works.

On Windows, a terminal opened before the install may not find `docker`. Open a new one, or use `C:\Program Files\Docker\Docker\resources\bin`.

## 3. Get the files

Put them in a folder called `wardrowbe` in the person's home folder.

- With git: `git clone https://github.com/vivekSeelam/wardrowbe-try-on.git wardrowbe`
- Without git: download and unzip https://github.com/vivekSeelam/wardrowbe-try-on/archive/refs/heads/main.zip

Run every command below from inside that folder.

## 4. Create the settings file

- Windows: `powershell -ExecutionPolicy Bypass -File setup/make-env.ps1`
- Mac or Linux: `sh setup/make-env.sh`

This creates `.env` with random secrets made for this computer. It never overwrites an existing `.env`.

If port 3000 or 8000 is taken, change `FRONTEND_PORT` or `BACKEND_PORT` in `.env`. If you change `FRONTEND_PORT`, put the same port in `NEXTAUTH_URL` and `APP_URL`.

## 5. Add their Gemini key

1. Ask them to open https://aistudio.google.com/apikey, sign in and create a key.
2. Try-on needs paid credit. Ask them to set up billing or add a small amount of credit there themselves. Never enter payment details for them.
3. Open the file for them (`notepad .env` on Windows, `open -e .env` on a Mac). They paste the key after `AI_API_KEY=` with no spaces or quotes, then save and close.

Check that it is filled in without showing it:

- Windows: `(Select-String -Path .env -Pattern '^AI_API_KEY=\S+' -Quiet)`
- Mac or Linux: `grep -Eq '^AI_API_KEY=[^[:space:]]+' .env && echo filled`

## 6. Build and start

```
docker compose build
docker compose up -d
```

The first build downloads a few GB and can take 10-20 minutes or more, depending on the connection. Then check:

```
docker compose ps
docker compose exec -T backend alembic current
docker compose exec -T backend python scripts/check_gemini.py
```

- All six services should be running, and `alembic current` should end with `(head)`. The database is prepared automatically when the backend starts. If it is not, read `docker compose logs backend --tail 50`.
- The Gemini check should show two `OK` lines. It does not make a paid picture. If it fails, it says why. After any change to `.env`, run `docker compose up -d` so the app picks it up.
- http://localhost:3000/login should open in a browser.

## 7. First use

Walk them through it:

1. Open http://localhost:3000. **Replace the pre-filled email** with their own, and use the same one every time. A different email opens an empty wardrobe. There is no password.
2. Finish the welcome steps, then add a few clothes: at least two tops, two bottoms and a pair of shoes. One item per photo, on a plain background.
3. Wait until the clothes are recognised, then use **Suggest** to get an outfit.
4. In **Settings > Try-on photo**, upload one full-length photo of themselves, facing the camera, in fitted clothes and even light.
5. Open an outfit and tap **See it on me**. It takes about 20 seconds and uses their credit.

Let them upload their own photo and press the button themselves.

## 8. Optional: use it on their phone

Tailscale makes a private connection between their own devices. Ask first.

1. Install it on the computer (Windows: `winget install -e --id Tailscale.Tailscale`, Mac: https://tailscale.com/download) and on the phone from its app store. They sign in to the **same account** on both.
2. Run `tailscale serve --bg http://127.0.0.1:3000`, using their port if they changed it. If it prints a link asking to turn on HTTPS, they open it and approve.
   On Windows, `tailscale` may be at `C:\Program Files\Tailscale\tailscale.exe`.
3. Run `tailscale serve status`. It must say **tailnet only**. Never use `tailscale funnel`.
4. In `.env`, set both `NEXTAUTH_URL` and `APP_URL` to the `https://...ts.net` address it shows, with no slash at the end. Run `docker compose up -d`.
5. They open that address on the phone with Tailscale connected, sign in with the same email, and can add it to the home screen.

From then on, use the `https://...ts.net` address on the computer too.

## 9. Before you finish

Tell them:

- The address to open, and which email they used.
- The computer must be awake with Docker Desktop open. After a restart, open Docker Desktop and the app starts by itself.
- The daily limit is `AI_IMAGE_DAILY_LIMIT` in `.env`. Every new picture costs money, including **Regenerate**.
- To stop the app: `docker compose stop`. To start it again: `docker compose start`.
- Never share the `.env` file. It contains their Gemini key.

## If something goes wrong

| What they see | What to do |
|---|---|
| "docker" is not recognised | Open Docker Desktop, then open a new terminal |
| Port is already in use | Change the port as in step 4, then `docker compose up -d` |
| Clothes stay on "processing" | Run the Gemini check, then `docker compose logs worker --tail 50` |
| No credit or billing error | They add credit in Google AI Studio |
| Try-on limit reached | It resets 24 hours after the first picture. There is also a limit of 5 a minute |
| The wardrobe is empty | They signed in with a different email |
| No Try-on photo in Settings | Check that the `AI_IMAGE_` lines are in `.env`, then `docker compose up -d` |
| Sign-in goes to the wrong address | `NEXTAUTH_URL` must match the address they open |
| The phone cannot connect | Check Tailscale is on for both devices and the computer is awake |
