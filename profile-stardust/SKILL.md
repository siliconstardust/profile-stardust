---
name: profile-stardust
description: Build an animated dark GitHub profile README with a hero banner, skill icons, project cards and a contribution constellation. Use when someone wants to create, redesign or animate their GitHub profile.
---

# Profile Stardust

Turn a plain GitHub profile into an animated dark page built from the person's real work:

- a hero banner with their name, roles and tech icons in orbit
- a skills panel with icon tiles
- project cards, each with a small animation that shows what the project does
- a constellation of the last 12 months, one star per active day, redrawn daily by a GitHub Action
- link buttons and a list of recently pushed repos

Everything is SVG stored in their own repo. The scripts use only the Python 3.10+ standard library.

## Files

| File | Use |
|---|---|
| `build.py` | `python3 build.py profile.json <folder>` writes the README, images, script and workflow |
| `preview.py` | `python3 preview.py <folder>` writes `<folder>/preview.html` to look at locally |
| `profile.example.json` | the settings file to copy |
| `data/icons.json` | the available icon names (the keys) |

Run them from this skill's folder, with full paths for the person's files.

## Steps

1. **Look at the real profile.** Ask for the GitHub username if you don't have it. Read their public repos: names, descriptions, languages, READMEs, live links and last push. Open the repos you plan to feature. Tell the person about anything that would embarrass them once visitors arrive: empty repos, missing READMEs, a committed `.env`, broken demo links.
2. **Write `profile.json`** from what you found. Ask only what you can't find out, such as the roles they want shown and their links.
   - Use facts from their repos or from them. Never invent skills, numbers or projects.
   - List only skills their work shows or they confirm. Interviewers ask about every icon.
   - Feature 2 to 6 projects, an even number if possible. Leave out forks and repos where they wrote none of the code.
   - Write each project description as one or two plain sentences, up to about 130 characters.
3. **Build and preview.** Run `build.py`, then `preview.py`, and look at the page yourself before showing it. Check that text fits, icons are readable and links are right.
4. **Change it until they like it.** Edit `profile.json` and build again. Don't edit the generated SVGs by hand.
5. **Publish only after a clear yes.** Say what will happen first: files go to a public repo named exactly like their username, and an existing README there is replaced (the builder keeps a copy as `README.old.md`; ask whether to keep that file).
   - If the repo exists, clone it and build into the clone. Otherwise create it.
   - Commit `README.md assets scripts .github`. Leave out `preview.html`.
   - The push starts the **Refresh profile** workflow, which draws the real contributions. Check that it finishes, then open `https://github.com/<username>` and check that every image loads.
6. **Suggest the finishing touches:** a one-line bio that matches the banner, and pins that match the featured projects.

## Settings

| Key | Notes |
|---|---|
| `username`, `name`, `intro` | required; `intro` may use Markdown |
| `roles` | required, 1 to 3 short items |
| `chips` | up to 2, such as a degree and a city |
| `theme` | `aurora` (violet and cyan, default), `ember`, `forest`, `rose`, `steel` |
| `orbit` | up to 8 icon names for the banner; defaults to the first skills |
| `skills` | required; groups with a `title` and up to 6 `icons` |
| `projects` | required; `name`, `description`, `url`, and optional `icons`, `art`, `button` |
| `more` | one optional Markdown line under the projects |
| `links` | up to 4: `label`, `handle`, `url`, optional `icon` |
| `skip` | repo names to leave out of "Recently pushed" |
| `credit` | `false` removes the small "Built with" line |

Pick the `art` that matches what the project does:

| `art` | Good for |
|---|---|
| `route` | maps, travel, delivery, planning |
| `bars` | algorithms, sorting, dashboards |
| `tree` | classification, decisions, file tools |
| `clusters` | recommendations, grouping, search |
| `network` | neural networks, AI, distributed systems |
| `wave` | audio, signals, sensors, time series |
| `code` | developer tools, editors, anything else |

## Rules

- Never push, create a repo or change a bio without a yes in this conversation.
- Never print tokens or write them to files.
- If an icon is missing, use the closest one the person agrees with, or leave it out.
