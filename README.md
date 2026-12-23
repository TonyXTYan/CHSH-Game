# $\mathbb{CHSH}\text{-}\mathbb{GAME}$

**CHSH Game** is a real-time multiplayer web app of the CHSH (Clauser-Horne-Shimony-Holt) Bell's inequality. 
Teams of two players answer random A/B/X/Y questions while a host dashboard tracks scores and CHSH statistics.


[![GitHub Release](https://img.shields.io/github/v/release/TonyXTYan/CHSH-Game?label=latest%20release)](https://github.com/TonyXTYan/CHSH-Game/releases/latest)
![GitHub last commit](https://img.shields.io/github/last-commit/TonyXTYan/CHSH-Game)
[![License](https://img.shields.io/github/license/TonyXTYan/CHSH-Game?color=blue)](https://github.com/TonyXTYan/CHSH-Game/blob/main/LICENSE)
[![cicd](https://img.shields.io/github/actions/workflow/status/TonyXTYan/CHSH-Game/python-tests.yml?label=ci%20cd&logo=githubactions&logoColor=white)](https://github.com/TonyXTYan/CHSH-Game/actions/workflows/python-tests.yml)
[![Codecov](https://img.shields.io/codecov/c/github/TonyXTYan/CHSH-Game?token=4A0LZVD95V&logo=codecov&logoColor=white)](https://app.codecov.io/gh/TonyXTYan/CHSH-Game/)

[![Python](https://img.shields.io/badge/python-3.11-grey.svg?style=flat&logo=python&logoColor=white&labelColor=black)](https://docs.python.org/3/whatsnew/3.12.html)
[![Socket.io](https://img.shields.io/badge/socket.io-black?logo=socketdotio&logoColor=white)](https://socket.io/)
[![Flask](https://img.shields.io/badge/flask-black?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Gunicorn](https://img.shields.io/badge/gunicorn-black?logo=gunicorn&logoColor=white)](https://gunicorn.org/)
[![render](https://img.shields.io/badge/render-black?logo=render&logoColor=white)](https://render.com/)
[![Fly.io](https://img.shields.io/badge/fly.io-black?logo=flydotio&logoColor=white)](https://fly.io/)
[![Eventlet](https://img.shields.io/badge/eventlet-black?logo=eventlet&logoColor=white)](https://eventlet.net/)


## Overview



- Live demo: 
    - ⚠️ As of May 2026, this game is hosted on the free[\*](https://community.fly.io/t/clarification-on-fly-ios-free-tier-and-billing-policy/20909/4)[^](https://fly.io/docs/about/pricing/) tier on [fly.io](https://fly.io) (Sydney server) and it only supports one game instance at a time across the entire internet. If you wish to host your own game or development, you can simply fork this repo and deploy your own instance. 
    - ⚠️ If you spot a live game is going on, please don't interrupt it! You can fork this repo and deployed within minutes for free on e.g. [render.com](https://render.com) or [fly.io](https://fly.io), which I have an instance hosted there too that you can freely play with.
    - Host: [chsh-game.***fly.dev***/dashboard](https://chsh-game.fly.dev/dashboard) ([chsh-game.***onrender.com***/dashboard](https://chsh-game.onrender.com/dashboard))
    - Player: [chsh-game.***fly.dev***](https://chsh-game.fly.dev) ([chsh-game.***fly.dev***](https://chsh-game.fly.dev))

![Player QR Code](https://genqrcode.com/embedded?style=0&inner_eye_style=0&outer_eye_style=0&logo=null&color=%23000000FF&background_color=%23FFFFFF&inner_eye_color=%23000000&outer_eye_color=%23000000&imageformat=svg&language=en&frame_style=0&frame_text=SCAN%20ME&frame_color=%23000000&invert_colors=false&gradient_style=0&gradient_color_start=%23FF0000&gradient_color_end=%237F007F&gradient_start_offset=5&gradient_end_offset=95&stl_type=1&logo_remove_background=null&stl_size=100&stl_qr_height=1.5&stl_base_height=2&stl_include_stands=false&stl_qr_magnet_type=3&stl_qr_magnet_count=0&type=0&text=https%3A%2F%2Fchsh-game.fly.dev&width=300&height=300&bordersize=2)



### New! v2
The game defaults to **AQM Joe Mode** and supports three modes:
- **Classic Mode** Standard CHSH Bell Test game in the style of how physics experiments are done.
- **Simplified Mode** Implementation of the CHSH game where player 1 only need to answer A/B questions, and player 2 only need to answer X/Y questions. 
- **AQM Joe Mode** Each player is asked about their favourite color or food.

Three themes:
- **Classic** A/B/X/Y question for both players.
- **Food Ingredients Theme**: 🍞(A) Bread or 🥟(B) Dumplings for player 1, 🥬(X) Lettuce or 🍫(Y) Chocolate for player 2.
- **AQM Joe Theme**: For color questions (A/B), both players answer either 🟢 Green or 🟥 Red; for food questions (X/Y), both players answer either 🫛 Peas or 🥕 Carrots. 

## How to play
TODO

<details>
<summary>Abstract Q&As (click to unfold)</summary>

- The game is designed to be played in a group setting, such as a classroom, auditorium, or at pubs. 

- This game requires **at least two players** (one team of two), though it's more fun with more teams. 
- In each round: 
    - Each player is independently assigned a random questions: **A**,**B**,**X** or **Y**.  
    - Players respond with either **True** or **False**, base on a shared strategy agreed upon before the game starts.
    - ***No communication*** is allowed during the game! 

**Winning condition:**
- In **Classic Mode**, the dashboard awards CHSH/correlation trophies:
    - Highest **balanced ⏐⟨Tr⟩⏐ 🎯** (consistency): if both players are asked the same question (A/A, B/B, X/X, or Y/Y), they should give the **same** answer.
    - Trace/4 = ⟨Tr⟩ = 1 if partners always agree, -1 if they always disagree, and 0 if they agree half of the time. The dashboard shows its size, ⏐⟨Tr⟩⏐, so always agreeing and always disagreeing both show as 1.
    - Balance = 1 if answers to each question are True/False about 50:50 of the time, and 0 if always the same.
    - Balanced |⟨Tr⟩| = 0.5 * (balance + |⟨Tr⟩|); higher is better.
    - Best **CHSH 🏆** (non-local correlation): if one player is asked **B** and the other is asked **Y**, they should answer **differently** as much as possible; for any other question pair, they should give the same response as much as possible.
- In **Simplified Mode** and **AQM Joe Mode**, the dashboard awards the success-rate **🏆** once a team has enough rounds. **Enough rounds** means the required question-pair coverage has been reached, not merely that many rounds have been played.
- In **AQM Joe Mode**, a round misses if one player says Green and the other Carrots, or if both say Peas. Every other round scores. Players who share the quantum state [below](#aqm-joe-mode) score every round, and sometimes both say Green. No plan agreed in advance can do both.
- In **AQM Joe Mode**, all 16 ordered item pairs are sampled, so after a 30-round demo a team may still not have enough rounds, or a trophy.
</details>

Dashboard notes:
- Teams progress independently; different teams can be on different round numbers.
- The **Connected Players** count includes dashboard socket clients as well as player clients.

<details>
<summary>Winning Strategy (click to unfold)</summary>

#### Normal human strategy
Note the following response table

| Question | A | B | X | Y |
|---|---|---|---|---|
| Response | T | T | T | F |

This strategy wins ⏐⟨Tr⟩⏐ = 1 and CHSH = 2.
To have balance = 1, two players need to share a sequence of bits $\{b_i\}$ where $b_i = 0$ means using the table and $b_i = 1$ means using the negation of the table, i.e. (F,F,F,T), this sequence could simply be even/odd bits of the current round number.

### Quantum strategy
See below

</details>

## The Physics
TODO 

### Simplified and Classic Mode
This game ask players to respond to questions, {A, B} and {X, Y},  
these correspond a measurement of the Bell state 

$$
\left| \psi \right\rangle = \frac{1}{\sqrt{2}} \left( \left| \uparrow_z \uparrow_z \right\rangle + \left| \downarrow_z \downarrow_z \right\rangle \right)
$$

in the basis of 

$$
\hat \sigma_\theta = \cos(\theta) \hat \sigma_z + \sin(\theta) \hat \sigma_x 
= \begin{pmatrix}
\cos(\theta) & \sin(\theta) \\
\sin(\theta) & -\cos(\theta)  
\end{pmatrix}
$$

where $\hat \sigma_z$ and $\hat \sigma_x$ are the Pauli matrices,
and

$$
\begin{align}
\begin{cases}
A: & \theta = 0 \\
B: & \theta = \frac{\pi}{2}
\end{cases}
\quad
\begin{cases}
X: & \theta = \frac{+\pi}{4} \\
Y: & \theta = \frac{-\pi}{4}
\end{cases}
\end{align}
$$

are the relevant angles of the measurement.

Some algebra exercises can show the expectation value of 

$$
E(\theta_A, \theta_B) = 
\mathcal P(\uparrow_{\theta_A} \uparrow_{\theta_B}) + 
\mathcal P(\downarrow_{\theta_A} \downarrow_{\theta_B}) -
\mathcal P(\uparrow_{\theta_A} \downarrow_{\theta_B}) -
\mathcal P(\downarrow_{\theta_A} \uparrow_{\theta_B}) = 
\left\langle \hat \sigma_{\theta_A} \hat \sigma_{\theta_B} \right\rangle = 
\cos(\theta_A - \theta_B). 
$$

Hence getting the CHSH 

$$
\mathcal S = E(A, X) + E(A, Y) + E(B, X) - E(B, Y) = 2\sqrt 2.
$$


[CHSH Inequality - Wikipedia](https://en.wikipedia.org/wiki/CHSH_inequality)

[LHVT - Wikipedia](https://en.wikipedia.org/wiki/Local_hidden-variable_theory)

[Bell's test - Wikipedia](https://en.wikipedia.org/wiki/Bell_test)

[2022 Nobel Prize in Physics](https://www.nobelprize.org/prizes/physics/2022/summary/)


### AQM Joe Mode

$$
\frac{1}{\sqrt{3}} \big( \vert c, p \rangle + \vert p, c\rangle - \vert c, c\rangle big)
$$
with
$$
\vert p \rangle = \frac{1}{\sqrt{2}} \big( \vert g \rangle + \vert r \rangle \big) 
\text{ and }
\vert c \rangle = \frac{1}{\sqrt{2}} \big( \vert g \rangle - \vert r \rangle \big)
$$



## Quick Start / Local Deployment

**Clone and set up:**
```bash
git clone https://github.com/TonyXTYan/CHSH-Game.git
cd CHSH-Game
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Run locally:**
```bash
gunicorn wsgi:app --worker-class eventlet --bind 0.0.0.0:8080
```
Visit [http://localhost:8080/](http://localhost:8080/) for the player view, and [http://localhost:8080/dashboard](http://localhost:8080/dashboard) for the dashboard. [http://localhost:8080/dashboard/view](http://localhost:8080/dashboard/view) shows the same live results without the game controls.
Feel free to change the port number `8080` in the command above.

The dashboard's join link and QR code use the address you open the dashboard at. If you open it at `localhost`, phones cannot follow that link: open the dashboard at your computer's network address instead, or set the address players should use:
```bash
JOIN_URL=http://192.168.1.20:8080 gunicorn wsgi:app --worker-class eventlet --bind 0.0.0.0:8080
```

**Changing the look:** the host can change the colors of every phone and dashboard under Advanced Controls > Look. `GAME_LOOK=clean-dark` sets the look a server starts with. To add one, give it a name in `src/looks.py` and its colors in `src/static/looks.css`.

**Quantum highlight:** in AQM Joe mode, the host can turn on Advanced Controls > Quantum highlight. It marks teams that both answered Green in the same round, have enough rounds and never missed. An agreed plan can only get there by risking a miss at least as likely as the Green pair, so without quantum help $n$ such rounds happen at most 1 time in $2^n$. The state in [AQM Joe Mode](#aqm-joe-mode) gives one in 1 of 12 two-color rounds, or about 1 in 48 of all rounds, and never misses. So about half of perfect quantum teams have one after 32 rounds, and nearly nine in ten after 100.

**Deploying to Fly.io:**

Each push to `master` goes live by itself once its tests and type checks pass (`.github/workflows/deploy.yml`). A deploy restarts the server and ends any game in progress, so pause deploys before a live event:

- **Pause:** set the repository variable `PAUSE_DEPLOYS` to `true` under [Settings > Secrets and variables > Actions > Variables](https://github.com/TonyXTYan/CHSH-Game/settings/variables/actions). Delete it, or set it to `false`, to resume. Merges made while paused go live with the next deploy.
- **Deploy by hand:** open [Deploy to Fly.io](https://github.com/TonyXTYan/CHSH-Game/actions/workflows/deploy.yml) and choose **Run workflow**. This works while paused, and does not wait for tests.

The workflow uses a Fly.io deploy token in the Actions secret `FLYIO_DEPLOY`. To deploy from your own computer instead:

Prerequisites: install the [Fly CLI](https://fly.io/docs/getting-started/installing-flyctl/).

Login to Fly (first time only):
```bash
fly auth login
```

Deploy from the repo root (`--ha=false` keeps one machine, because the game state is in its memory):
```bash
fly deploy --remote-only --ha=false
```

Check deployment status:
```bash
fly status
fly logs          # View live logs
fly open          # Open the app in your browser
```

The `fly.toml` is configured to scale to zero after 1 hour of inactivity. For always-on hosting, set `min_machines_running = 1` in `fly.toml`.

**Deploying to Render.com:**  
Start command:  
```bash
gunicorn wsgi:app --worker-class eventlet
```

Won't work, but at some point I'd like this game to run asynchronously across multiple cpu and/or servers.
```bash
gunicorn wsgi:app --worker-class eventlet --workers 4
gunicorn wsgi:app --worker-class eventlet --workers 4 --bind 0.0.0.0:8080
```


## Testing

Install dev dependencies first (once):
```bash
pip install -r requirements-dev.txt
```

| Command | What it runs |
|---|---|
| `pytest --cov=src --cov-branch --cov-report=xml tests/` | Full suite with branch coverage (matches CI) |
| `pytest tests/unit/` | Unit tests only — no server required, fast |
| `pytest tests/integration/` | Integration tests — spawns a gunicorn server on port 8080 |
| `pytest tests/browser/` | Plays the game through the real pages in Chromium — run `playwright install chromium` once first |
| `pytest tests/unit/test_game_logic.py -v` | Single file, verbose output |

The `conftest.py` session fixture starts a real gunicorn process automatically when integration tests are collected, and tears it down afterwards. Set `TESTING=1` in your environment to suppress eventlet monkey-patching in the test process (the fixture does this by default).

The browser tests are skipped if Chromium is not installed. Set `CHROMIUM_PATH` to use a Chromium you already have. They need internet access for the Socket.IO script. The coverage report does not include the pages' JavaScript.

Type checking (non-blocking, matches CI):
```bash
mypy src
pyright src
```

CI runs the full suite on Python 3.11 on every push to `main`/`master` and on all pull requests ([`.github/workflows/python-tests.yml`](.github/workflows/python-tests.yml)).

## Load Testing
The `chsh_load_test.py` script simulates many teams and players. See [`LOAD_TEST_README.md`](load_test/LOAD_TEST_README.md) for more details.


## Acknowledgements
- Over 99% of the code was AI generated, vibe coded, thanks to GitHub Copilot, OpenAI Codex, Cursor, Manus, DeepSeek, Claude Code, Qwen and more. Billions maybe trillions of tokens have burned up in vibe coding this app. 
