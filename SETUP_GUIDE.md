# Setup guide: from GitHub to a running dashboard

Follow this on the **new laptop** (Windows). Do the steps in order, and run one command at a time in PowerShell.

**How it works:** GitHub carries the project files. Docker supplies Python and all the packages, so you don't install Python on the new laptop.

| Part | What you do | How often |
|---|---|---|
| A | Put the project on GitHub from the first laptop | Once |
| B | Install Git and Docker | Once |
| C | Download the project | Once |
| D | Start the dashboard | Every time |
| E | Check that it works | After setup |
| F | Move changes between laptops | Every time you work |

---

## Part A: On the first laptop

The new laptop can only download what is already on GitHub.

1. Push the latest work with `git push`.
2. Open https://github.com/Ravi8043/zippto_analytics. You should see folders such as `app`, `sql` and `data`, and files such as `Dockerfile` and `compose.yaml`.

If `Dockerfile` is missing, the latest work hasn't been pushed. Run `git push` on the first laptop.

---

## Part B: Install the tools on the new laptop

### B1. Open PowerShell

Press the Windows key, type `PowerShell` and press Enter.

### B2. Install Git

```powershell
winget install --id Git.Git -e
```

If `winget` isn't recognised, download Git from https://git-scm.com and keep the default options.

**Close PowerShell and open it again**, then check:

```powershell
git --version
```

You should see something like `git version 2.52.0`.

### B3. Install WSL

Docker needs WSL, which lets Windows run Linux. Right-click PowerShell, choose **Run as administrator**, and run:

```powershell
wsl --install
```

**Restart the laptop** when it finishes. If an Ubuntu window opens and asks for a username and password, choose any you like. This project doesn't use them.

### B4. Install Docker Desktop

```powershell
winget install --id Docker.DockerDesktop -e
```

Or download it from https://www.docker.com/products/docker-desktop. Restart if it asks you to.

### B5. Start Docker

1. Open **Docker Desktop** from the Start menu.
2. Read and accept its terms if it asks. You can skip signing in.
3. Wait until it says the engine is running.

Then check in a new PowerShell window:

```powershell
docker info --format "{{.ServerVersion}}"
```

A version number, such as `29.10.2`, means Docker is ready. An error means the engine hasn't started yet.

---

## Part C: Download the project

### C1. Go to the Desktop

```powershell
cd ([Environment]::GetFolderPath("Desktop"))
```

### C2. Download it from GitHub

```powershell
git clone https://github.com/Ravi8043/zippto_analytics.git
```

A public repository doesn't ask you to sign in. This creates a folder called `zippto_analytics`.

### C3. Go into the folder

```powershell
cd zippto_analytics
```

**Every command from here on must be run inside this folder.**

### C4. Check the files are there

```powershell
dir
```

You should see `Dockerfile`, `compose.yaml`, `app`, `data`, `sql` and `src`. The cleaned data and results are included, so you don't need to rebuild them.

---

## Part D: Start the dashboard

### D1. Build and start

```powershell
docker compose up --build
```

The first time, this downloads Linux, Python and the packages, so it can take several minutes. After that it's much faster.

It's ready when you see `Local URL: http://localhost:8501`. Ignore the Network and External addresses it also prints, because they won't work. Leave this window open, because closing it stops the dashboard.

### D2. Open it

Go to **http://localhost:8501** in your browser.

### D3. Stop it

Press `Ctrl + C` in the PowerShell window, then tidy up:

```powershell
docker compose down
```

This doesn't delete any project files.

### D4. Start it next time

Open Docker Desktop, open PowerShell in the project folder, and run:

```powershell
docker compose up
```

---

## Part E: Check that it works

1. The Overview page opens and shows the headline about night orders losing money.
2. All 7 pages in the left menu open.
3. On Overview, set **Hour band** to `Night 0-4`. Margin per order should match question 6 on the **12 questions** page.
4. Run the tests. If the dashboard is running, use a second PowerShell window in the same folder:

```powershell
docker compose run --rm app python -m pytest -q
```

The last line should say `41 passed`.

### Other useful commands

| To do this | Run this |
|---|---|
| Rebuild the data and results | `docker compose run --rm app python src/build.py` |
| Rebuild the PDF report | `docker compose run --rm app python src/report.py` |
| Restart the dashboard after rebuilding data | `docker compose restart` |
| Update packages after a requirements file changes | `docker compose up --build` |

The container shares the project folder. Code edits show up when you refresh the page.

---

## Part F: Move changes between laptops

### F1. Tell Git who you are (once on the new laptop)

This email is visible in a public repository. To keep yours hidden, use the private address from GitHub → Settings → Emails. Leave out `--global` to change only this project.

```powershell
git config --global user.name "Your Name"
```
```powershell
git config --global user.email "your-github-email"
```

### F2. Before you start working

```powershell
git pull
```

### F3. When you finish

```powershell
git add -A
```
```powershell
git commit -m "Say what you changed"
```
```powershell
git push
```

The first push opens a browser window to sign in to GitHub.

**Always pull before you start and push when you finish**, on both laptops. This avoids conflicting versions.

---

## If something goes wrong

| What you see | What to do |
|---|---|
| `git` or `docker` is not recognised | Close PowerShell and open it again. If that doesn't help, restart the laptop. |
| `failed to connect to the docker API` | Docker isn't running. Open Docker Desktop and wait for the engine to start. |
| Docker says virtualization is not enabled | Turn on virtualization (Intel VT-x or AMD SVM) in the laptop's BIOS settings, then restart. |
| Docker says WSL is missing or too old | Run `wsl --update`, then restart Docker Desktop. |
| `port is already allocated` or `ports are not available` | Something else is using 8501. In `compose.yaml`, change `127.0.0.1:8501:8501` to `127.0.0.1:8502:8501` and open http://localhost:8502. |
| `no configuration file provided` | You're in the wrong folder. Repeat step C3. |
| `repository not found` | Check the link is typed correctly and the repository is still public. |
| `git push` says permission denied (403) | You're signed in to a different GitHub account. Sign in as `Ravi8043`, or add your account under the repository's Settings → Collaborators. |
| `destination path already exists` | It's already downloaded. Skip to C3, then run `git pull`. |
| The page doesn't open | Wait for the `Local URL` line, then use http://localhost:8501. |
| `git push` is rejected | The other laptop pushed newer work. Run `git pull`, then `git push`. |

---

## What GitHub doesn't carry

- **`.streamlit/secrets.toml`:** this will hold the AI key once the chat is built. Copy it yourself and never commit it.
- **Claude's chat history and your global `CLAUDE.md`:** the project's own `CLAUDE.md` does come along, so Claude can pick up the work on the new laptop.
