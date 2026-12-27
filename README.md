# Nucleon FX plugin gallery

A site that fills itself from GitHub. Every night it finds the public repositories of
`owner` (in `config.json`) with the topic `vst-plugin`, and makes a card and a page for each plugin.

## Set up once

1. Put the contents of this folder in a new public repository called `<owner>.github.io`. Include the hidden folder `.github`.
2. Check `owner` in `config.json`.
3. In that repository: *Settings → Pages → Source*: **GitHub Actions**.
4. *Actions → Site → Run workflow*.

The site is then at `https://<owner>.github.io`.

## Add a plugin repository

1. Add the **topic** `vst-plugin`: on the repository's main page, the gear next to *About*. A topic is not the same as a git tag.
2. Publish a release. Drafts and pre-releases are skipped. File names must contain `Windows`, `macOS` or `Linux`.
3. Recommended: add `docs/gallery.json`. Without it, the repository gets one simple card from its name and description.

A new plugin or version appears after the next nightly run, or straight away with *Run workflow*.
Remove the topic to take a repository off the site.

## docs/gallery.json

| Field | Meaning |
|---|---|
| `formats` | `["VST3"]` or `["VST3", "AU"]`; decides the install text |
| `signed` | `true` once the plugins are signed and notarised; the Terminal step then disappears |
| `manual` | path of the manual in the repository |
| `notes` | lines shown on every page of this repository |
| `download_note` | line under the download buttons |
| `plugins` | one entry per plugin: `name`, `file` (bundle name without .vst3), `description`, `about`, `tags` (three at most), `types` (optional, see below), `picture`, `thumbnail` (16:9), `audio` (mp3), `order` |

Pictures and sound that do not exist yet are left out, so an `audio` path can be filled in early.

## Filter buttons

The buttons above the gallery come from `types` in `config.json`: the name of the button, then the tags that belong to it.
A plugin with the tag `delay` appears under *Delay* by itself. A button only shows when at least one plugin belongs to it.

For a plugin that belongs under more buttons than its three tags can say, add this to its entry in `docs/gallery.json`:

    "types": ["Multi-effect", "Delay", "Reverb"]

A filter has its own address, for example `https://nucleonfx.github.io/?type=delay`.

## Look and text

`style.css` for the look and the number of columns (at the bottom), `index.md` for the front page, `installing.md` for the install help.
