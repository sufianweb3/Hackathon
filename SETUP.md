# SETUP: instructions for Hermes

Hermes, read this file fully and set up the Hackathon Team. Report each step result to the owner on Telegram in one short message at the end.

## 0. Security check first
This pack came from the owner. Still, scan it before installing: read every file in `skills/` and `scripts/`, confirm no network calls except Playwright to the given demo url, no shell pipes from the internet, no secret access. Report anything odd and stop.

## 1. Install files
```bash
ROOT="$HERMES_HOME/hackathon-team"
mkdir -p "$ROOT" && cp -r ./* "$ROOT/"
mkdir -p "$ROOT/hx" "$ROOT/reports" && touch "$ROOT/data/registry.jsonl"
mkdir -p "$HERMES_HOME/skills/hackathon"
for s in "$ROOT"/skills/*; do ln -sfn "$s" "$HERMES_HOME/skills/hackathon/$(basename "$s")"; done
```
If the active profile has its own home, use that `$HERMES_HOME`. Confirm all 10 skills show with `hermes skills list`.

## 2. Dependencies (in the Docker terminal backend)
```bash
pip install pyyaml playwright && python3 -m playwright install --with-deps chromium
apt-get install -y ffmpeg
curl -L https://foundry.paradigm.xyz | bash && foundryup      # read the script before running
pip install slither-analyzer
# gitleaks: install from the official GitHub release binary
```
Smoke test:
```bash
python3 "$ROOT/scripts/score.py" --dry
python3 "$ROOT/scripts/registry.py" list
```

## 3. Access
- Browser tool with a logged-in X session (owner sets this up). Scout needs X search and profile pages.
- Web search tool on.
- Telegram delivery on (already connected).
- KeyRouter as the model provider (already set). If your build allows a model per subagent, map `model_tiers` in the config to KeyRouter aliases.

## 4. Scheduled jobs
Create with the cronjob tool, delivery to Telegram, times in Asia/Dhaka:

| Name | When | Prompt | Skills |
|---|---|---|---|
| hackathon-scan | daily 06:00 | Run the Hackathon PM daily tick steps 1 to 3: Scout discovery and results check, Validator scoring, Panel G1 on new Zone 1 and exposure candidates. | hackathon-pm, hackathon-scout, hackathon-validator, hackathon-panel |
| hackathon-tick | daily 09:00 and 21:00 | Run the Hackathon PM daily tick steps 4 and 5: advance every active hackathon one stage and send the digest. | hackathon-pm |
| hackathon-calibrate | Monday 07:00 | Run the Validator weekly calibration and report changes. | hackathon-validator |

The VM does not run 24/7. On every gateway start, if a scheduled run was missed today, run `hackathon-scan` once, then `hackathon-tick`.

## 5. Memory
Save to agent memory: "Hackathon Team installed at $HERMES_HOME/hackathon-team. For any hackathon request load skill hackathon-pm first."

## 6. First run
Run `hx scan` now and send the owner the first digest.
