# Campus map

The map is drawn by the app itself as inline SVG from one file,
[`app/static/campus/campus.json`](../app/static/campus/campus.json): no map service, no API key
and no scripts. It is an original, simplified sample plan (not the official campus map), with
8 placeholder buildings, paths and landmarks on a 1000 × 700 grid.

## Use it for your own campus

The bundled plan is sample data only. To set up your own campus:

1. Copy `app/static/campus/campus.json` to a new file, for example `my-campus.json`.
2. Edit it:
   - `name` is shown on the map page and `short_name` on the home page ("My campus · what's on").
   - Each building has an `id` (short, e.g. `"A"`). Events store it, so don't change one
     that is in use.
   - Each building also has a `name`, a `shape` (corner points `[x, y]`, with `0,0`
     top-left and `1000,700` bottom-right) and `label_at` (where its letter goes).
   - `areas` are lawns and water, `paths` are walkways and `landmarks` are dots such as the
     main entrance.
3. Set `CAMPUS_CONFIG=my-campus.json` in `.env` (or edit the bundled file directly), then
   restart the app.

If the file has a mistake, pages show an error and the app log names the problem (for
example a repeated building id), so open `/map` after every edit.

Admins choose the building from a dropdown on the event form, plus an optional room and a
one-line "Getting there". Events without a building (all events made before this feature)
simply show no map.

---

[← Back to the README](../README.md) · [All docs](README.md)
