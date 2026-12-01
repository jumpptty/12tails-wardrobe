# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

The **12 Tails Wardrobe (ห้องแต่งตัว)**: a three.js page where players dress any 12 Tails hero in every outfit, colour,
face, prop and move, with a public copy at https://12tails-wardrobe.jumpthai.workers.dev that the 12 Tails Bible's hub
opens from its ห้องแต่งตัว tile. It split from `jumpptty/12tails-video` (the skits and dance videos) on 2026-11-09 so
wardrobe and video sessions never share commits, notes or uncommitted files (user: "a clear line between them").

**Read `NOTES.md` first** and append to it during the session, not at the end. **Then `HANDOFF.md`:** do what it lists
for this PC and delete each done item. A step the other PC must take (a rebuild after pulling, a publish, a file to
carry) goes there and gets pushed with the commit; never leave it only in a message to the user (user 2026-11-09). Every script lives in `pipeline/`,
never only in a session scratch dir.

## Two PCs

| | Home PC | Office PC |
|---|---|---|
| This folder | `D:\12tails-wardrobe` | `C:\work\12tails-wardrobe` |
| Video repo (read only) | `D:\12tails-video` | `C:\work\12tails-video` |
| Bible repo (game rips, decompiles) | `D:\12tails` | `C:\Users\Jump\Desktop\12tails` |

Code and data move by git (`origin` = private GitHub `jumpptty/12tails-wardrobe`): `wardrobe\data` is tracked since
2026-11-10 (user: "one repo for now"), byte for byte (`.gitattributes`: no CRLF conversion), so a data rebuild ends with
committing and pushing the changed data, and the other PC pulls. (Before, it moved as a tar through Google Drive:
`pipeline\transfer_to_drive.ps1 -Dest <folder>`, kept as a fallback.) Builds that read the game rips or TTO's bundles
(the full data build, the TTO effects) run at home; the office builds what its files allow. Scripts find the video
folder as their sibling (`<this folder>\..\12tails-video`) and the Bible under either PC's path.

## The line between this repo and the video repo

- Read the video folder's extracted files (`outfits\`, `tex\faces_tto\`, `props\json\`, `props\tex\`, `tto_assets\`,
  `tot_assets\`) and the Bible's rips; never write or commit in either. If a wardrobe change needs a fresh extraction
  (a new prop, a new outfit), say so: the extraction scripts belong to the video repo (except the TTO pets, Bloom Pulse
  and the bundle fetch, which extract in this repo: `wardrobe_tto_fetch.py`, `wardrobe_pets.py`, `wardrobe_tto_trinkets.py`,
  into the git-ignored `tto_assets/`).
- The video repo reads this one as its sibling (its trailer, published, was retired 2026-11-10): its skits read `wardrobe\data`
  (`placements.json`, `icons.json`, the office's prop and face fallbacks), its `extract_tto_props.py` reads
  `item_map.json`. Renaming or moving those breaks it: note any such change in NOTES.md and tell the user.
- A session for video work runs in the video folder, one for wardrobe work here.

## Running things

- The page: `wardrobe.cmd` serves this folder on http://127.0.0.1:8771 and opens `wardrobe/`.
- Data: `pipeline\wardrobe_data.py` and its siblings (`wardrobe_icons.py`, `wardrobe_placements.py`, `wardrobe_tot.py`,
  `wardrobe_ui_assets.py`, `wardrobe_editions.py`, `bb_item_codes.py`, `wardrobe_nicknames.py`: the players' nicknames
  from the Bible's class guide, rerun when the Bible's nicknames change; `wardrobe_pets.py`: the pets, `wardrobe_tto_trinkets.py`:
  Bloom Pulse, `wardrobe_tto_faces.py`: TTO's own faces from a decrypted client, rerun after `wardrobe_data.py`,
  `wardrobe_tto_legend_r.py`: the Legend's red star R (70 ดด.), rerun after `wardrobe_data.py` / `wardrobe_icons.py`,
  `wardrobe_tot_icons.py`: the ToT Student placeholder icon, rerun after `wardrobe_icons.py`,
  `wardrobe_tto_fetch.py`: decrypts TTO's bundles from the live install; the pet and trinket builds read a decrypted
  TTO client, NOTES.md "pets: built"); each docstring has its exact command line.
  Icons are 2x upscales (user 2026-11-13): after a build that adds icons, `py -3.10 pipeline\wardrobe_icons_upscale.py`
  (home PC: Real-ESRGAN; it takes the Bible's own upscale where one exists); `--check` lists any left at game size.
  Plain Python runs as `uv run --no-project --with <pkgs> python ...` or `py -3`, never a global `pip install`.
- Tests: `py -3 -m unittest pipeline.test_wardrobe_publish pipeline.test_wardrobe_props_tex pipeline.test_repo_rules pipeline.test_wardrobe_community pipeline.test_wardrobe_icons_upscale pipeline.test_wardrobe_fx_textures pipeline.test_wardrobe_nicknames pipeline.test_wardrobe_tto_fetch pipeline.test_wardrobe_convert pipeline.test_wardrobe_pets pipeline.test_wardrobe_tto_trinkets pipeline.test_wardrobe_placements`;
  `node --test pipeline/test_site_worker.mjs`;
  `powershell -ExecutionPolicy Bypass -File pipeline\test_adopt_from_video.ps1`.
- Browser checks are the norm (unlike the Bible's rule): `pipeline\wardrobe_moves_check.py`, `wardrobe_menu_check.py`
  (the piece menu), `wardrobe_sets_check.py`, `wardrobe_weapon_slot_check.py` (the one weapon topic), `wardrobe_nick_check.py` (the pickers' search and the Bible's nicknames), `wardrobe_fx_check.py`, `wardrobe_outfit_alpha_check.py` (outfits opaque, as the game's
  RGB24 + Diffuse), `wardrobe_pet_check.py` (the pet on stage, its picker, camera and downloads), `wardrobe_bloompulse_check.py`,
  `wardrobe_pets_live_check.py` (the pets on a published copy: the dist folder before a deploy, the live URL after),
  `wardrobe_tot_legend_check.py` (ToT's 70ดด, legend T; its build `wardrobe_tot_legend_r_extract.py` + `wardrobe_tot_legend_r.py`, home PC),
  `wardrobe_tto_pets_check.py` (the TTO pet picker, `wardrobe/tto_pets.html`), `wardrobe_faces_check.py` (every class's
  20 TTO faces in the face picker), `wardrobe_legend_r_check.py` (the Legend R set per class: worn, placed, different, starred icons),
  `wardrobe_tot_live_check.py` (ToT's student set on a published copy), `wardrobe_set_ribbon_check.py` (the set
  ribbon's Thai text centred by eye)
  (headless Playwright, pinned `uv run --no-project --with playwright==1.65.1 python -I pipeline/<check>.py`), and an isolated Playwright context for anything else so the user's own browser window is left alone.
- Painting a skin (a reskin / repaint, `pipeline\wardrobe_bat_robe.py` and its like): open the live view for the user
  before the first pass (user 2026-11-12: "please remember the script for this live view, it's really good"):
  `py -3 pipeline\wardrobe_serve.py 8771`, then
  `http://127.0.0.1:8771/pipeline/wardrobe_skin_live.html?cls=<class>&outfit=<outfit>&face=<n>&skin=/<the png, under the repo>`:
  the real 3D page wearing the skin, put on again after every pass, the flat texture beside it.
  Design only from what the reference image shows (user 2026-11-13: "absolutely no biases"): never identify, look up
  or name the reference character, and never fill in parts the image doesn't show from knowledge of it. Load the
  `reskin-from-image` skill (`.claude/skills/`) at the start of any skin task; the user can also invoke it as
  `/reskin-from-image`.
- The public copy: `py -3 pipeline\wardrobe_publish.py --out wardrobe_dist`, then deploy (NOTES.md "Online copy"):
  Claude may deploy when the user asks for it (user 2026-11-09: "please change that Claude.md setting then deploy"),
  always from an empty folder, never from the video folder. Online it carries BB content plus the TTO items in `wardrobe\tto_released.json` (the
  user's content rule, enforced by the publish; TTO is preview only online: no downloads or uploads, and no community
  skins for TTO pieces at all; uploading onto TTO pieces is for the local copy only). ToT goes online only as the released
  list names it (since 2026-12-01 the student set: user "please Add ToT student uniform to the live deployment too"), the same
  way: preview only, scrambled, with ToT's logo. The deploy names the Worker script
  `pipeline\site_worker.mjs` (the community skins' send route; NOTES.md "Online copy"). Community skins: two separate
  uploads: อัปโหลดลายของคุณ stays in the visitor's browser; ส่งลายนี้ให้ทีมงาน sends one skin to the user's private
  Discord channel; approved (✅) ones come in with `pipeline\wardrobe_community.py`, then publish + deploy.

## How the user works

- The audience is Thai: every on-screen word is Thai, numbers stay digits; check Thai mark placement wherever text is
  rendered.
- Thai text centred in a box is centred **by eye, on the measured ink**, not by the code's convention (flex /
  line-height / `vertical-align: middle` centre the font's line box, and Thai marks above and below make that look off).
  Measure the text with its วรรณยุกต์ and สระ (่ ้ ๊ ๋, ิ ี ึ ื ั ็ ์ above, ุ ู below), assume they may be there
  when the text can change, and offset to match; check with a screenshot. Method: NOTES.md "Thai text: centring by eye".
- When a look is being picked, mock several variants side by side so the user picks visually.
- No usage guard (user 2026-11-13: "lift the usage guard permanently"): workflows and long agent runs go on whatever
  the account's weekly usage; don't start `pipeline/usage_watch.py` beside them (the script stays, `--once` prints the
  current % if asked). A workflow resumes (resumeFromRunId) only in the session that ran it: elsewhere, re-run just the
  unfinished agents.
- Game behaviour (skill clips, their order and timing): read the Bible first, `12t_reference/<class>-skill-reference.md`
  and the skill cards in `12t_projects/bible/index.html`; the decompiled code only for what they don't cover
  (`pipeline\clip_calls.js`, `clip_flow.js`). A new game-mechanic finding belongs in the Bible's reference too: tell the
  user and offer to add it there (that repo has its own rules, its `AGENTS.md` §4).
- The Bible's hub links here; its `bible-hub-tools` skill describes the tile. A change to the site's URL is one line
  there (the user's to publish).
