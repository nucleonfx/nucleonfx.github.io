#!/usr/bin/env python3
"""Fill the site from GitHub: every public repo of OWNER with the topic TOPIC and a
published release becomes one or more gallery cards with a page each.

A repo can describe itself in docs/gallery.json (several plugins, pictures,
effect types, install names). Without that file it gets one card made from its name and description.
Standard library only."""
import base64, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
OWNER = os.environ.get("GALLERY_OWNER") or CFG["owner"]
TOPIC = os.environ.get("GALLERY_TOPIC") or CFG["topic"]
API = "https://api.github.com"
INFO = "docs/gallery.json"

PLATFORMS = [  # label, file name must match, preferred file types first
    ("Windows", r"win", (".exe", ".msi", ".zip")),
    ("macOS", r"mac|osx|darwin", (".pkg", ".dmg", ".zip")),
    ("Linux", r"linux|ubuntu", (".zip", ".tar.gz", ".tar.xz", ".deb")),
]
def q(value):  # JSON is valid YAML, so quoting is always safe
    return json.dumps(value, ensure_ascii=False)

def get(url):
    """JSON from the API, or None for 404. Any other error stops the build,
    so a hiccup at GitHub never publishes an empty gallery."""
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise

def find_repos():
    repos, page = [], 1
    while True:
        batch = get(f"{API}/users/{OWNER}/repos?per_page=100&page={page}")
        if batch is None:
            sys.exit(f"GitHub user or organization not found: {OWNER}")
        repos += batch
        if len(batch) < 100:
            return [r for r in repos if TOPIC in r["topics"] and not r["archived"] and not r["private"]]
        page += 1

def contents(repo, path):
    ref = urllib.parse.quote(repo["default_branch"])
    return get(f"{API}/repos/{repo['full_name']}/contents/{urllib.parse.quote(path)}?ref={ref}")

def raw_url(repo, path):
    """Address of a file in the repo, or None if the file is not there."""
    if path and contents(repo, path):
        return f"https://raw.githubusercontent.com/{repo['full_name']}/{repo['default_branch']}/{urllib.parse.quote(path)}"

def read_info(repo):
    found = contents(repo, INFO)
    if not found:
        return {}
    try:
        return json.loads(base64.b64decode(found["content"]))
    except ValueError as e:
        sys.exit(f"{repo['full_name']}: {INFO} is not valid JSON: {e}")

def downloads(release):
    found = {}
    for label, pattern, types in PLATFORMS:
        hits = [a for a in release["assets"]
                if re.search(pattern, a["name"], re.I) and a["name"].lower().endswith(types)]
        if hits:
            found[label] = min(hits, key=lambda a: next(i for i, t in enumerate(types) if a["name"].lower().endswith(t)))
    return found

def effect_types(plugin):
    """The filter buttons a plugin belongs to. Its own "types" come first; without
    them, its tags are looked up in the "types" list of config.json."""
    words = {w.lower() for w in plugin.get("types") or plugin.get("tags", [])}
    return [label for label, names in CFG.get("types", {}).items() if words & {label.lower(), *names}]

def write_filters(kinds):
    """filters.md: the filter buttons, only for types that have a plugin."""
    buttons = [{"label": label, "plugins": [slug for slug, types in kinds.items() if label in types]}
               for label in CFG.get("types", {})]
    data = {"total": len(kinds), "types": [b for b in buttons if b["plugins"]]}
    (ROOT / "filters.md").write_text("```{anywidget} ./gallery-filter.mjs\n" + q(data) + "\n```\n", encoding="utf-8")

def install_steps(files, bundle, formats, signed):
    vst3 = f"`{bundle}.vst3`" if bundle else "the `.vst3`"
    out = []
    for label, a in files.items():
        zipped = a["name"].lower().endswith((".zip", ".tar.gz", ".tar.xz"))
        out += [f"### {label}", ""]
        if not zipped:
            out += ["Run the installer, then rescan plugins in your DAW.", ""]
        elif label == "Windows":
            out += [f"Unzip, copy {vst3} to `C:\\Program Files\\Common Files\\VST3`, then rescan plugins in your DAW.", ""]
        elif label == "Linux":
            out += [f"Unzip, copy {vst3} to `~/.vst3`, then rescan plugins in your DAW.", ""]
        else:
            out += [f"Unzip and copy {vst3} to `~/Library/Audio/Plug-Ins/VST3`.", ""]
            if "AU" in formats:
                au = f"`{bundle}.component`" if bundle else "the `.component`"
                out += [f"For Logic and GarageBand, copy {au} to `~/Library/Audio/Plug-Ins/Components`.", ""]
            if not signed and bundle:
                out += ["macOS blocks plugins that are not signed by Apple. Run this once in Terminal, for the files you copied:", "",
                        "```bash", f'xattr -dr com.apple.quarantine ~/Library/Audio/Plug-Ins/VST3/"{bundle}.vst3"']
                if "AU" in formats:
                    out += [f'xattr -dr com.apple.quarantine ~/Library/Audio/Plug-Ins/Components/"{bundle}.component"']
                out += ["```", ""]
            out += ["Then rescan plugins in your DAW.", ""]
    return out

def main():
    out = ROOT / "plugins"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.md"):
        old.unlink()
    cards, seen, kinds = [], set(), {}
    for repo in sorted(find_repos(), key=lambda r: r["name"].lower()):
        release = get(f"{API}/repos/{repo['full_name']}/releases/latest")  # no drafts, no pre-releases
        files = downloads(release) if release else {}
        if not files:
            print(f"skip {repo['name']}: no published release with a Windows, macOS or Linux file")
            continue
        info = read_info(repo)
        topics = [t for t in repo["topics"] if t not in (TOPIC, "vst", "vst3", "juce", "audio-unit")]
        plugins = info.get("plugins") or [{
            "name": re.sub(r"[-_]+", " ", repo["name"]), "description": repo["description"] or "",
            "tags": topics[:3], "picture": CFG["screenshot"], "audio": CFG["audio_demo"]}]
        formats, version, date = info.get("formats", ["VST3"]), release["tag_name"], release["published_at"][:10]
        for p in plugins:
            name, text = p["name"], p.get("description", "")
            slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
            if slug in seen:
                sys.exit(f"Two plugins are called '{name}'. Give one of them another name.")
            seen.add(slug)
            kinds[slug] = effect_types(p)
            picture, audio = raw_url(repo, p.get("picture")), raw_url(repo, p.get("audio"))
            thumb = raw_url(repo, p.get("thumbnail")) or picture
            page = ["---", f"title: {q(name)}", f"description: {q(text)}", "site:", "  hide_outline: true", "---", "", text, ""]
            if picture:
                page += [f"```{{image}} {picture}", f":alt: The {name} window", "```", ""]
            if p.get("about"):
                page += [p["about"], ""]
            if audio:
                page += ["## Listen", "", "```{anywidget} ../audio-player.mjs", q({"src": audio}), "```", ""]
            page += ["## Download", ""]
            page += ["{button}" + f"`{l} · {a['size'] / 1e6:.0f} MB <{a['browser_download_url']}>`" for l, a in files.items()]
            page += ["", *([info["download_note"], ""] if info.get("download_note") else [])]
            links = [f"Version {version.lstrip('v')}, {date}", f"[What's new]({release['html_url']})"]
            if info.get("manual"):
                links.append(f"[Manual]({repo['html_url']}/blob/{repo['default_branch']}/{urllib.parse.quote(info['manual'])})")
            links.append(f"[Source code]({repo['html_url']})")
            page += [" · ".join(links), ""]
            page += [x for n in info.get("notes", []) for x in (n, "")]
            page += ["## Install", ""] + install_steps(files, p.get("file"), formats, info.get("signed", False))
            (out / f"{slug}.md").write_text("\n".join(page), encoding="utf-8")
            card = {"title": name, "url": f"./plugins/{slug}.md", "description": text,
                    "platforms": list(files), "tags": p.get("tags", [])[:3], "date": date}
            if thumb:
                card["thumbnail"] = thumb
            cards.append((p.get("order", 100), name, card))
            print(f"add  {name} {version}: {', '.join(files)} [{', '.join(kinds[slug]) or 'no effect type'}]")
    cards.sort(key=lambda c: c[:2])
    (ROOT / "gallery.yml").write_text(
        "".join("- " + "\n  ".join(f"{k}: {q(v)}" for k, v in c.items()) + "\n" for *_, c in cards) or "[]\n", encoding="utf-8")
    write_filters(kinds)
    if not cards:
        sys.exit(f"No plugins found for {OWNER} with topic '{TOPIC}'. The site was not updated.")

if __name__ == "__main__":
    main()
