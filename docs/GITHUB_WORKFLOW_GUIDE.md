# GitHub Workflow Guide for Beginners

This guide explains how to understand, maintain, update, and safely manage the **GeoJourney-2026** repository on GitHub using VS Code and Antigravity.

Repository URL: [https://github.com/AkashDas-AI/GeoJourney-2026](https://github.com/AkashDas-AI/GeoJourney-2026)

---

## A. Understanding Git and GitHub

- **Repository (repo):** A project folder tracked by Git. You have two copies:
  - **Local repository:** The folder on your computer (`<PROJECT_ROOT>`).
  - **Remote repository:** The public copy hosted on GitHub.
- **Commit:** A saved snapshot of selected changes with a short message describing what changed and why.
- **Branch:** A named timeline of commits. This project uses one primary branch: **`main`**.
- **`origin`:** The default nickname for your remote GitHub repository (`https://github.com/AkashDas-AI/GeoJourney-2026.git`).
- **Push:** Upload new local commits from your computer to `origin` on GitHub.
- **Pull:** Download new commits from `origin` on GitHub to your local computer.
- **GitHub Actions:** Automated checks that run on GitHub servers whenever you push or open a pull request.
- **How local and remote stay synchronized:** You make changes locally, commit them, and `git push origin main`. GitHub then shows your latest commits and runs automated checks.

---

## B. Understanding the GitHub Repository Interface

When you open `https://github.com/AkashDas-AI/GeoJourney-2026` in a browser:

- **Code:** Displays all tracked files and folders (`src/`, `config/`, `docs/`, `scripts/`, `images/`, `.github/workflows/`, `README.md`).
- **README:** Rendered automatically below the file list as the project landing page.
- **Commits and history:** Click the clock/commit count link above the file list to inspect every commit and its exact diff.
- **Branches:** Click the branch dropdown (`main`) to view or switch branches.
- **Actions:** Shows automated workflow runs (`Python CI`, `Code Quality`, `Documentation Validation`, `Security and Privacy Checks`, `Dependency Graph`).
- **Issues:** Track bugs, ideas, or future improvements.
- **Pull requests:** Propose, review, and merge changes from a branch into `main`.
- **Settings:** Configure repository description, visibility, Actions permissions, and security options.
- **Security:** View Dependabot alerts, Dependabot security updates, secret scanning alerts, and push protection status.
- **Insights:** View commit activity, contributors, dependency graph, and repository traffic.

---

## C. Making Future Updates Using VS Code and Antigravity

Follow this safe step-by-step workflow every time you edit the project:

1. Open the existing local repository folder in VS Code.
2. Open a terminal and inspect your current status:
   ```powershell
   git status
   ```
3. Make your code or documentation edits.
4. Review exactly what changed before staging:
   ```powershell
   git diff
   ```
5. Run the local validation scripts (no private `Timeline.json` needed for checks):
   ```powershell
   .\.venv\Scripts\python.exe scripts\check_python.py --check-imports
   .\.venv\Scripts\python.exe scripts\validate_docs.py
   .\.venv\Scripts\python.exe scripts\check_privacy.py
   ```
6. Stage only the specific files you want to include:
   ```powershell
   git add <filename>
   ```
7. Commit using a meaningful conventional commit message:
   ```powershell
   git commit -m "type(scope): short description"
   ```
   Common types used in this repository: `feat`, `fix`, `docs`, `ci`, `test`, `refactor`, `chore`.
8. Push your commit to GitHub:
   ```powershell
   git push origin main
   ```
9. Open the **Actions** tab on GitHub to confirm automated checks pass.
10. Refresh the repository page to verify your update appears on GitHub.

### Quick Command Reference

| Command | What It Does |
| :--- | :--- |
| `git status` | Shows your branch, modified files, staged files, and untracked files. |
| `git diff` | Shows line-by-line changes you made that are not yet staged. |
| `git add <filename>` | Marks a specific file to be included in the next commit. |
| `git commit -m "type(scope): description"` | Saves your staged changes as a new local commit. |
| `git push origin main` | Uploads your local `main` commits to GitHub. |
| `git pull origin main` | Downloads and merges new commits from GitHub into your local `main`. |
| `git log --oneline` | Displays a compact list of commit hashes and messages. |

---

## D. Updating the README

- **Adding screenshots:** Save only approved, privacy-safe PNG or JPG files inside `images/`, then add a relative Markdown link in `README.md`:
  ```markdown
  ![Opening Overview](images/opening_overview.png)
  ```
  Always verify screenshots do not reveal sensitive home locations or coordinates before committing.
- **Adding a hosted video link:** In the `## Video Preview` section of `README.md`, replace the placeholder note with your verified public link.
- **Updating project metrics:** Keep numbers consistent across `README.md` and `docs/` (`INDEX.md`, `PROJECT_OVERVIEW.md`, `GEOSPATIAL_PROCESSING_AND_ROUTING.md`, `PRIVACY_AND_GEOMETRY_CLIPPING.md`).
- **Adding new documentation:** Put new Markdown files inside `docs/` using `FULL_UPPERCASE` filenames without numbers, link them from `docs/INDEX.md` and `README.md`, and run `scripts/validate_docs.py`.

---

## E. Using GitHub Actions

1. Open the **Actions** tab on GitHub.
2. Click any workflow run in the list to inspect its jobs.
3. Green checkmarks mean passed; red Xs mean failed; yellow/grey circles mean queued or in progress.
4. Click a failed job and expand the failed step to read the exact error log.
5. If a failure was a temporary runner or network issue, click **Re-run jobs** -> **Re-run failed jobs**.

### Why CI Does Not Render the Final Video

- Your private `Timeline.json` export is **never** uploaded to GitHub, so CI has no access to it.
- Rendering `1,560` frames (`1080 x 1920`) locally requires cached satellite/terrain tiles and takes several minutes of compute.
- CI only verifies syntax, config JSON, imports, documentation structure/links, and privacy/secret patterns.

---

## F. Repository Safety Rules

- **Never commit `Timeline.json`:** It contains sensitive personal location history and Wi-Fi scan records.
- **Understand `.gitignore`:** It tells Git to ignore `Timeline.json`, `data/intermediate/`, `data/tiles_cache/`, `outputs/previews/`, `outputs/final/`, `logs/`, `.venv/`, `.env*`, `*.pem`, and `*.key`.
- **Never hardcode secrets:** Do not put API keys, passwords, or tokens inside `.py`, `.json`, or `.md` files.
- **Inspect before committing:** Run `git status` and `git diff --staged` before every commit.
- **Important Git history rule:** Deleting a sensitive file in a later commit does **not** erase it from earlier commits in Git history. If a secret or private file is ever pushed publicly, treat it as exposed immediately (rotate credentials or contact GitHub guidance for history removal).

---

## G. Options for Publishing the Final Video (`~55 MB` MP4)

The rendered video (`outputs/final/google_maps_timeline_2026.mp4`, `55.03 MB`) exceeds GitHub's recommended `50 MB` file size guideline and should stay out of normal Git history.

| Option | Pros | Cons | Best For |
| :--- | :--- | :--- | :--- |
| **External Video Hosting** (e.g., YouTube unlisted/public, Vimeo, cloud drive) | Instant browser playback, zero repo bloat, easy mobile viewing | Hosted outside GitHub | Embedding a clickable preview link in `README.md` |
| **GitHub Release Asset** | Hosted directly alongside your repo, free for public repos, keeps Git history tiny | Downloads rather than auto-playing inline | **Recommended** for sharing the original MP4 file |
| **Git LFS (Large File Storage)** | Keeps file references versioned in Git | Uses storage/bandwidth quotas and adds setup friction | Large binary datasets updated frequently |

---

## H. Common Mistakes and Safe Recovery

- **Undo unstaged edits to one file** *(discards local unsaved edits in that file)*:
  ```powershell
  git restore <filename>
  ```
- **Unstage a file you accidentally ran `git add` on** *(keeps your edits safely on disk)*:
  ```powershell
  git restore --staged <filename>
  ```
- **Accidentally staged a private file before committing:**
  Run `git restore --staged <filename>`, confirm it is listed in `.gitignore`, and verify with `git status` before committing anything.
- **Fix a typo in your most recent local commit message** *(only if you have NOT pushed it yet)*:
  ```powershell
  git commit --amend -m "type(scope): corrected message"
  ```
- **Undo a pushed commit safely** *(creates a new reverse commit without rewriting shared history)*:
  ```powershell
  git revert <commit-hash>
  git push origin main
  ```
- **Push rejected (`non-fast-forward`):**
  Run `git pull origin main` first, resolve any conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) in VS Code, run the validation scripts, commit, and push again.
- **Failed GitHub Actions run:**
  Inspect the failed step log in the **Actions** tab, fix the root cause locally, re-run the matching script in `scripts/`, commit the fix, and push to `main`.

> **Avoid destructive commands** like `git push --force` or `git reset --hard` on `main` unless you fully understand what commits or unsaved files they will permanently overwrite.
