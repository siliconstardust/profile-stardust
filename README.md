# Profile Stardust

A free skill that turns a plain GitHub profile into an animated dark page, built from your real projects.

![Example profile](example.png)

## What you get

- A banner with your name and your tech icons in orbit
- A skills panel with 69 tech icons to choose from
- Project cards with small animations that match what each project does
- A constellation of your last 12 months, where every active day is a star. It looks good even if you don't commit every day.
- A GitHub Action that updates it all daily

There are five colour themes: `aurora`, `ember`, `forest`, `rose` and `steel`. Everything is stored in your own repo, with no outside image services.

## Use it with Claude

Install the skill:

```bash
npx skills add siliconstardust/profile-stardust --skill profile-stardust
```

Or copy the `profile-stardust` folder into `~/.claude/skills/`. Then ask:

```text
Use the profile-stardust skill to build my GitHub profile. My username is YOUR_USERNAME.
Show me a preview before you publish anything.
```

## Use it without AI

You need Python 3.10 or newer.

```bash
git clone https://github.com/siliconstardust/profile-stardust
cd profile-stardust/profile-stardust
cp profile.example.json profile.json        # then edit it
python3 build.py profile.json ../my-profile
python3 preview.py ../my-profile            # open my-profile/preview.html
```

Push everything in `my-profile` except `preview.html` to a public repo named exactly like your username. The first push starts the daily update.

## Credits

Made by [Renuka Bagade](https://github.com/siliconstardust). Code is under the [MIT License](LICENSE).

- Icons: [Devicon](https://devicon.dev) (MIT) and [Simple Icons](https://simpleicons.org) (CC0). Logos belong to their owners.
- Fonts: Space Grotesk and Inter (SIL Open Font License)
- The idea of an animated profile skill was inspired by [sudoengineer's GitHub Profile, Alive](https://github.com/Yadavbalbir/sudoengineer-resources/tree/main/github-profile). This one is built separately, with its own graphics.
