#!/usr/bin/env python3
"""Write the two profile cards, and the README's Upstream sentence, from the GitHub API.

Upstream card: the pull requests he has sent to repositories he does not own, how
many of them merged, are open or closed, and which projects the merges landed in.
Languages card: the share of code per language across his public, non-fork
repositories.

Every figure comes from the API at run time. Nothing is typed into either card,
so neither can drift away from the account it describes.

The rule this script follows: it either writes a correct card or it writes nothing
at all. If the API call fails, if the response does not parse, if the result set is
incomplete, or if the numbers do not add up, it exits non-zero and leaves the
existing files exactly as they were. It never falls back to zeros.

The cards are drawn in the language of the profile README's own cards: same ground,
border, radius, type stacks and accent, and a light twin for the light theme.

Usage:
    python3 tools/oss_card.py --variant upstream --theme dark --labels tools/card-labels.json \
        --out assets/upstream-dark.svg --snapshot-out "$RUNNER_TEMP/upstream.json"
    python3 tools/oss_card.py --variant upstream --theme light --labels tools/card-labels.json \
        --out assets/upstream-light.svg --snapshot-in "$RUNNER_TEMP/upstream.json"
    python3 tools/oss_card.py --variant languages --theme dark \
        --out assets/languages-dark.svg --snapshot-out "$RUNNER_TEMP/languages.json"
    python3 tools/oss_card.py --variant languages --theme light \
        --out assets/languages-light.svg --snapshot-in "$RUNNER_TEMP/languages.json"

The snapshot pair matters: one API read feeds both themes, so the dark and light
cards can never disagree about a number, and the languages card's per-repository
calls happen once per run instead of twice.

Environment:
    GITHUB_TOKEN (optional; raises the API rate limit, not required for public data)
"""

import argparse
import datetime
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter

API = "https://api.github.com"

W = 1200
H = 212
LW = 495
LH = 150

MONO = "'SFMono-Regular', 'Cascadia Mono', Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"

# Advance widths, Helvetica/Arial metrics in 1/1000 em. They are used only to keep a
# project name and its count together inside a column; the factor in advance() covers
# the wider fallbacks (DejaVu, Segoe) that browsers pick up instead.
ADVANCE = {
    " ": 278, "!": 278, "\"": 355, "#": 556, "$": 556, "%": 889, "&": 667, "'": 191,
    "(": 333, ")": 333, "*": 389, "+": 584, ",": 278, "-": 333, ".": 278, "/": 278,
    ":": 278, ";": 278, "<": 584, "=": 584, ">": 584, "?": 556, "@": 1015,
    "[": 278, "\\": 278, "]": 278, "^": 469, "_": 556, "`": 333,
    "{": 334, "|": 260, "}": 334, "~": 584,
    "A": 667, "B": 667, "C": 722, "D": 722, "E": 667, "F": 611, "G": 778, "H": 722,
    "I": 278, "J": 500, "K": 667, "L": 556, "M": 833, "N": 722, "O": 778, "P": 667,
    "Q": 778, "R": 722, "S": 667, "T": 611, "U": 722, "V": 667, "W": 944, "X": 667,
    "Y": 667, "Z": 611,
    "a": 556, "b": 556, "c": 500, "d": 556, "e": 556, "f": 278, "g": 556, "h": 556,
    "i": 222, "j": 222, "k": 500, "l": 222, "m": 833, "n": 556, "o": 556, "p": 556,
    "q": 556, "r": 333, "s": 500, "t": 278, "u": 556, "v": 500, "w": 722, "x": 500,
    "y": 500, "z": 500,
}


def advance(value, size, weight=None):
    """Approximate rendered width of a string, deliberately on the generous side."""
    total = sum(ADVANCE.get(character, 556) for character in value)
    if weight == "700":
        total *= 1.04
    return total * size / 1000.0 * 1.12

THEMES = {
    "dark": {
        "ground": "#151E2E",
        "border": "#26334A",
        "text": "#F1F5F9",
        "secondary": "#9AA9BE",
        "muted": "#64748B",
        "accent": "#38BDF8",
        "track": "#1B2739",
    },
    "light": {
        "ground": "#FFFFFF",
        "border": "#D7DEE8",
        "text": "#0B1220",
        "secondary": "#475569",
        "muted": "#64748B",
        "accent": "#0284C7",
        "track": "#EDF1F6",
    },
}

ONES = ("zero one two three four five six seven eight nine ten eleven twelve "
        "thirteen fourteen fifteen sixteen seventeen eighteen nineteen").split()
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def fail(message):
    print("card: " + message, file=sys.stderr)
    sys.exit(1)


def words(n):
    """His README spells its counts out; anything past ninety-nine stays a figure."""
    if 0 <= n < 20:
        return ONES[n]
    if 20 <= n < 100:
        tens, ones = divmod(n, 10)
        return TENS[tens] if ones == 0 else "%s-%s" % (TENS[tens], ONES[ones])
    return str(n)


# ---------------------------------------------------------------- GitHub data

def api_get(url, token):
    data = api_get_any(url, token)
    if not isinstance(data, dict) or "items" not in data:
        fail("GitHub API response has no items: %s" % str(data)[:200])
    return data


def api_get_any(url, token):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "oss-card",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
    except urllib.error.HTTPError as error:
        fail("GitHub API returned HTTP %s for %s" % (error.code, url))
    except Exception as error:
        fail("GitHub API request failed for %s: %s" % (url, error))
    try:
        return json.loads(body)
    except Exception as error:
        fail("GitHub API returned something that does not parse: %s" % error)


def fetch_pull_requests(login, since, token):
    query = "author:%s is:pr created:>=%s" % (login, since)
    items = []
    page = 1
    total = None
    while True:
        url = "%s/search/issues?q=%s&per_page=100&page=%d&sort=created&order=desc" % (
            API, urllib.parse.quote(query), page)
        data = api_get(url, token)
        if data.get("incomplete_results"):
            fail("GitHub says the search result is incomplete; refusing to draw partial numbers")
        if not isinstance(data.get("total_count"), int):
            fail("GitHub response has no total_count")
        total = data["total_count"]
        batch = data["items"]
        if not isinstance(batch, list):
            fail("GitHub response items is not a list")
        items.extend(batch)
        if len(items) >= total or not batch:
            break
        page += 1
        if page > 10:
            fail("more than 1000 pull requests match; this card is not built for that")
    if len(items) != total:
        fail("collected %d of %d results; refusing to draw partial numbers" % (len(items), total))
    if not items:
        fail("no pull requests found for %s since %s; refusing to write zeros" % (login, since))
    return items


def summarize(items, login, highlight):
    merged = 0
    open_count = 0
    closed = 0
    per_project = Counter()
    open_per_project = Counter()
    projects = set()

    for item in items:
        repo_url = item.get("repository_url")
        if not isinstance(repo_url, str) or "/repos/" not in repo_url:
            fail("item without a repository: %s" % str(item)[:200])
        repo = repo_url.split("/repos/", 1)[1]
        if repo.count("/") != 1:
            fail("unexpected repository name: %s" % repo)
        if repo.split("/")[0].lower() == login.lower():
            continue  # the card is about work in other people's projects
        pull = item.get("pull_request")
        if not isinstance(pull, dict):
            fail("result %s#%s is not a pull request" % (repo, item.get("number")))
        projects.add(repo)
        if pull.get("merged_at"):
            merged += 1
            per_project[repo] += 1
        elif item.get("state") == "open":
            open_count += 1
            open_per_project[repo] += 1
        elif item.get("state") == "closed":
            closed += 1
        else:
            fail("unexpected state %r on %s#%s" % (item.get("state"), repo, item.get("number")))

    if merged + open_count + closed == 0:
        fail("every matching pull request is in a repository of his own; refusing to write zeros")
    if sum(per_project.values()) != merged:
        fail("per-project split does not add up to the merged count")
    if merged == 0:
        fail("no merged pull requests in the window; refusing to write a zero")

    return {
        "total": merged + open_count + closed,
        "merged": merged,
        "open": open_count,
        "closed": closed,
        "projects": len(projects),
        "per_project": per_project,
        "highlight_open": open_per_project.get(highlight, 0),
    }


# ------------------------------------------------------------ GitHub languages

def fetch_repos(login, token):
    """His own public repositories, forks left out: a fork's code is not his."""
    repos = []
    page = 1
    while True:
        url = "%s/users/%s/repos?per_page=100&type=owner&page=%d" % (API, login, page)
        data = api_get_any(url, token)
        if not isinstance(data, list):
            fail("GitHub repo list is not a list: %s" % str(data)[:200])
        repos.extend(data)
        if len(data) < 100:
            break
        page += 1
        if page > 10:
            fail("more than 1000 repositories; this card is not built for that")
    mine = [repo for repo in repos
            if isinstance(repo, dict) and not repo.get("fork") and not repo.get("private")]
    if not mine:
        fail("no public non-fork repositories for %s; refusing to write zeros" % login)
    return mine


def fetch_language_bytes(login, token):
    """Bytes per language across those repositories, summed from the languages endpoint."""
    totals = Counter()
    repos = fetch_repos(login, token)
    for repo in repos:
        name = repo.get("full_name")
        if not isinstance(name, str) or name.count("/") != 1:
            fail("unexpected repository name: %r" % (name,))
        data = api_get_any("%s/repos/%s/languages" % (API, name), token)
        if not isinstance(data, dict):
            fail("language response for %s is not an object" % name)
        for language, count in data.items():
            if not isinstance(count, int) or count < 0:
                fail("language byte count for %s in %s is not a number: %r"
                     % (language, name, count))
            totals[language] += count
    if not totals or sum(totals.values()) <= 0:
        fail("the API returned no language bytes; refusing to write zeros")
    return totals, len(repos)


def summarize_languages(totals, exclude, top, repo_count):
    total_bytes = sum(totals.values())
    kept = [(name, count) for name, count in totals.items()
            if name not in exclude and count > 0]
    if not kept:
        fail("every language is on the exclude list; refusing to write an empty card")
    kept.sort(key=lambda item: (-item[1], item[0]))
    kept_bytes = sum(count for _, count in kept)
    rows = [{"name": name, "share": int(round(100.0 * count / kept_bytes))}
            for name, count in kept[:top]]
    rows = [row for row in rows if row["share"] > 0]
    if not rows:
        fail("every language rounds to zero percent; refusing to write zeros")
    if sum(row["share"] for row in rows) > 100:
        fail("the language shares add up to more than 100 percent")
    return {"rows": rows, "total_bytes": total_bytes, "kept_bytes": kept_bytes,
            "repos": repo_count, "languages_seen": len(totals),
            "hidden_share": int(round(100.0 * (total_bytes - kept_bytes) / total_bytes))}


# ------------------------------------------------------------------- the card

def esc(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def text(x, y, value, size, fill, family=SANS, weight=None, spacing=None, anchor=None):
    bits = ['<text x="%s" y="%s" font-family="%s" font-size="%s"' % (x, y, family, size)]
    if weight:
        bits.append(' font-weight="%s"' % weight)
    if spacing is not None:
        bits.append(' letter-spacing="%s"' % spacing)
    if anchor:
        bits.append(' text-anchor="%s"' % anchor)
    bits.append(' fill="%s">%s</text>' % (fill, esc(value)))
    return "".join(bits)


def cells(numbers, labels):
    """The merged projects, longest list first, as (name, count) pairs."""
    ranked = sorted(numbers["per_project"].items(), key=lambda item: (-item[1], item[0]))
    short = [repo.split("/")[1] for repo, _ in ranked]
    duplicates = {name for name in short if short.count(name) > 1}
    out = []
    for repo, count in ranked:
        if repo in labels:
            name = labels[repo]
        elif repo.split("/")[1] in duplicates:
            name = repo.replace("/", "_")
        else:
            name = repo.split("/")[1]
        out.append((name, count))
    out.sort(key=lambda item: (-item[1], item[0]))
    return out


def render(numbers, labels, theme_name):
    theme = THEMES[theme_name]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
        'role="img" aria-label="%s">' % (
            W, H, W, H,
            esc("%d merged pull requests across %d projects" % (numbers["merged"],
                                                                numbers["projects"]))),
        '<rect x="0.75" y="0.75" width="%s" height="%s" rx="18" fill="%s" stroke="%s" '
        'stroke-width="1.5"/>' % (W - 1.5, H - 1.5, theme["ground"], theme["border"]),
    ]

    # left block: the mono label row, the accent bar, the figure
    parts.append(text(34, 44, "UPSTREAM", 14, theme["accent"], MONO, spacing=2))
    parts.append('<rect x="34" y="56" width="46" height="4" rx="2" fill="%s"/>' % theme["accent"])
    parts.append(text(34, 122, str(numbers["merged"]), 64, theme["text"], SANS,
                      weight="700", spacing="-1.5"))
    parts.append(text(34, 150, "merged pull requests", 17, theme["secondary"]))

    # divider and the three counts
    parts.append('<line x1="300" y1="42" x2="300" y2="176" stroke="%s" stroke-width="1"/>'
                 % theme["border"])
    rows = [
        (str(numbers["total"]), "opened"),
        (str(numbers["open"]), "open"),
        (str(numbers["closed"]), "closed"),
    ]
    y = 96
    for value, label in rows:
        parts.append(text(336, y, value, 22, theme["text"], SANS, weight="700"))
        parts.append(text(392, y, label, 17, theme["secondary"]))
        y += 38

    # the projects the merges went into: three fixed columns, each sized to the widest
    # name it holds, so a name and its count stay together instead of the count being
    # pushed out to the edge of the card. Leftover width becomes even gutter.
    grid_left = 528
    grid_right = 1132
    name_size = 18
    gap = 14
    placed = cells(numbers, labels)
    shown = placed[:6]
    columns = []
    for index in range(3):
        items = shown[index::3]
        if not items:
            continue
        width = max(advance(name, name_size) + gap + advance(str(count), name_size, "700")
                    for name, count in items)
        columns.append([items, width])
    if columns:
        used = sum(width for _, width in columns)
        room = grid_right - grid_left - used
        gutter = room / (len(columns) - 1) if len(columns) > 1 else 0
        x = grid_left
        for items, width in columns:
            for row, (name, count) in enumerate(items):
                y = 96 + row * 38
                parts.append(text(round(x, 1), y, name, name_size, theme["secondary"]))
                parts.append(text(round(x + width, 1), y, str(count), name_size,
                                  theme["text"], SANS, weight="700", anchor="end"))
            x += width + gutter
    if len(placed) > 6:
        parts.append(text(grid_right, 134, "+%d more" % (len(placed) - 5), 18,
                          theme["muted"], SANS, anchor="end"))

    highlighted = numbers["highlight_open"]
    if highlighted:
        parts.append(text(grid_left, 172, "and %d open in flutter/flutter" % highlighted, 15,
                          theme["muted"]))

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def render_languages(numbers, theme_name):
    theme = THEMES[theme_name]
    rows = numbers["rows"]
    label = "Most used languages: " + ", ".join(
        "%s %d percent" % (row["name"], row["share"]) for row in rows)
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
        'role="img" aria-label="%s">' % (LW, LH, LW, LH, esc(label)),
        '<rect x="0.75" y="0.75" width="%s" height="%s" rx="18" fill="%s" stroke="%s" '
        'stroke-width="1.5"/>' % (LW - 1.5, LH - 1.5, theme["ground"], theme["border"]),
        text(22, 26, "LANGUAGES", 11, theme["accent"], MONO, spacing=1.6),
        '<rect x="22" y="33" width="30" height="3" rx="1.5" fill="%s"/>' % theme["accent"],
    ]
    widest = max(row["share"] for row in rows) or 1
    count = len(rows)
    top_y, bottom_y = 58.0, 136.0
    spacing = min(24.0, (bottom_y - top_y) / (count - 1)) if count > 1 else 0.0
    start = top_y + ((bottom_y - top_y) - spacing * (count - 1)) / 2.0
    for index, row in enumerate(rows):
        y = round(start + index * spacing, 1)
        parts.append(text(22, y, row["name"], 13, theme["secondary"]))
        parts.append('<rect x="132" y="%d" width="250" height="4" rx="2" fill="%s"/>'
                     % (y - 4, theme["track"]))
        width = max(4.0, 250.0 * row["share"] / widest)
        parts.append('<rect x="132" y="%d" width="%.1f" height="4" rx="2" fill="%s" '
                     'opacity="%s"/>' % (y - 4, width, theme["accent"],
                                          round(1.0 - index * 0.15, 2)))
        parts.append(text(473, y, "%d%%" % row["share"], 13, theme["text"], SANS,
                          weight="700", anchor="end"))
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


# --------------------------------------------------------------- the sentence

def sentence(numbers):
    """The shape his README already uses, with every count filled from the API."""
    line = ("%s changes sent upstream across %s projects I build on: %s merged, "
            "%s pull requests open, %s closed."
            % (words(numbers["total"]), words(numbers["projects"]), words(numbers["merged"]),
               words(numbers["open"]), words(numbers["closed"])))
    return line[0].upper() + line[1:]


# --------------------------------------------------------------------- output

def plain(value):
    """Counters and nested containers turned into something json can hold."""
    if isinstance(value, Counter):
        return dict(value)
    if isinstance(value, dict):
        return {key: plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    return value


def save_snapshot(path, variant, numbers):
    """One API read, two themes drawn from it, so the pair can never disagree."""
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"variant": variant, "numbers": plain(numbers)}, handle,
                      indent=1, sort_keys=True)
    except Exception as error:
        fail("could not write the snapshot %s: %s" % (path, error))


def load_snapshot(path, variant):
    try:
        with open(path, encoding="utf-8") as handle:
            payload = json.load(handle)
    except Exception as error:
        fail("could not read the snapshot %s: %s" % (path, error))
    if not isinstance(payload, dict) or payload.get("variant") != variant:
        fail("snapshot %s is not a %s snapshot" % (path, variant))
    numbers = payload.get("numbers")
    if not isinstance(numbers, dict):
        fail("snapshot %s holds no numbers" % path)
    for key in ("per_project", "open_per_project"):
        if key in numbers:
            if not isinstance(numbers[key], dict):
                fail("snapshot %s has a malformed %s" % (path, key))
            numbers[key] = Counter(numbers[key])
    return numbers

def write_all_atomically(files):
    """Write every file, or none of them: temp files first, then one rename each."""
    staged = []
    try:
        for path, content in files:
            directory = os.path.dirname(os.path.abspath(path)) or "."
            if not os.path.isdir(directory):
                fail("output directory does not exist: %s" % directory)
            temporary = path + ".tmp"
            with open(temporary, "w", encoding="utf-8") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            staged.append((temporary, path))
    except Exception as error:
        for temporary, _ in staged:
            try:
                os.remove(temporary)
            except OSError:
                pass
        fail("could not stage the output: %s" % error)
    for temporary, path in staged:
        os.replace(temporary, path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--login", default="Ghon4")
    parser.add_argument("--variant", choices=("upstream", "languages"), default="upstream")
    parser.add_argument("--theme", choices=("dark", "light"), default="dark")
    parser.add_argument("--out", required=True)
    parser.add_argument("--sentence-out", default=None,
                        help="write the README's Upstream sentence to this file too")
    parser.add_argument("--exclude", default="HTML,CMake,C++,CSS,JavaScript,Jupyter Notebook",
                        help="comma-separated languages the languages card leaves out")
    parser.add_argument("--top", type=int, default=5,
                        help="how many languages the languages card shows")
    parser.add_argument("--window-days", type=int, default=30)
    parser.add_argument("--highlight", default="flutter/flutter",
                        help="repository whose open pull requests get called out")
    parser.add_argument("--today", default=None, help="override the window end (YYYY-MM-DD)")
    parser.add_argument("--labels", default=None,
                        help="JSON file mapping owner/repo to the name shown on the card")
    parser.add_argument("--snapshot-out", default=None,
                        help="write the numbers this run fetched, so another theme can reuse them")
    parser.add_argument("--snapshot-in", default=None,
                        help="draw from numbers saved by --snapshot-out instead of calling the API")
    args = parser.parse_args()

    today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()
    since = (today - datetime.timedelta(days=args.window_days)).isoformat()

    labels = {}
    if args.labels:
        try:
            with open(args.labels, encoding="utf-8") as handle:
                labels = json.load(handle)
        except Exception as error:
            fail("could not read the labels file %s: %s" % (args.labels, error))
        if not isinstance(labels, dict):
            fail("the labels file must be an object of owner/repo to name")

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""

    if args.variant == "languages":
        exclude = {name.strip() for name in args.exclude.split(",") if name.strip()}
        if args.snapshot_in:
            numbers = load_snapshot(args.snapshot_in, "languages")
        else:
            totals, repo_count = fetch_language_bytes(args.login, token)
            numbers = summarize_languages(totals, exclude, args.top, repo_count)
            if args.snapshot_out:
                save_snapshot(args.snapshot_out, "languages", numbers)
        write_all_atomically([(args.out, render_languages(numbers, args.theme))])
        print("card: languages/%s  repos %d  languages seen %d  bytes %d"
              % (args.theme, numbers["repos"], numbers["languages_seen"],
                 numbers["total_bytes"]))
        print("card: share " + ", ".join("%s %d%%" % (row["name"], row["share"])
                                         for row in numbers["rows"]))
        print("card: wrote " + args.out)
        return

    if args.snapshot_in:
        numbers = load_snapshot(args.snapshot_in, "upstream")
    else:
        items = fetch_pull_requests(args.login, since, token)
        numbers = summarize(items, args.login, args.highlight)
        if args.snapshot_out:
            save_snapshot(args.snapshot_out, "upstream", numbers)

    outputs = [(args.out, render(numbers, labels, args.theme))]
    line = sentence(numbers)
    if args.sentence_out:
        outputs.append((args.sentence_out, line + "\n"))
    write_all_atomically(outputs)

    print("card: %s/%s  window %s..%s  opened %d  merged %d  open %d  closed %d  projects %d"
          % (args.variant, args.theme, since, today.isoformat(), numbers["total"],
             numbers["merged"], numbers["open"], numbers["closed"], numbers["projects"]))
    print("card: merged split " + ", ".join(
        "%s %d" % item for item in sorted(numbers["per_project"].items(),
                                          key=lambda item: (-item[1], item[0]))))
    print("card: sentence " + line)
    print("card: wrote " + args.out)


if __name__ == "__main__":
    main()
