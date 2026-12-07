## What changed

<!-- One or two sentences. Link the issue if there is one: "Fixes #12". -->

## How I checked it

<!-- Pages you opened, commands you ran. Screenshots help for UI changes. -->

## Checklist

- [ ] `python -m pytest` passes, and new behaviour has a test
- [ ] Any database change is a **new, additive** Alembic migration (no renames or drops)
- [ ] `app/registrations/service.py` is not weakened; `REGISTRATION_MODE` stays `safe`
- [ ] No secrets, `.env`, keys, `instance/` or `build/` files are included
- [ ] New settings are optional, have safe defaults and are listed in `.env.example`
- [ ] UI changes work on a phone and with the keyboard
