# SkillPath

**Smart career discovery and skill gap analysis for students.**

SkillPath is a Django web application. A student explores careers, takes a short interest
assessment, sees ranked career matches, chooses a career, rates their current skills, and receives
a skill-gap analysis and an ordered learning roadmap.

The matching feature is a **transparent Python rule-based engine**. It is not generative AI and it
does not use a trained machine-learning model. Every number can be explained to an examiner.

---

## 1. What is included

| Area | Status |
| --- | --- |
| Homepage, register, login, logout | Done |
| Student dashboard with both journeys | Done |
| Career discovery: category → field → career | Done |
| Interest quiz: 18 scenario questions, one at a time, saved answers | Done |
| Primary/secondary interest areas with explanations and score bars | Done |
| Ranked recommendations with match % and reasons | Done |
| Career profile (description, tasks, tools, skills) | Done |
| Skill self-assessment (0–100) | Done |
| Skill gap analysis with summary statistics | Done |
| Learning roadmap with not started / in progress / completed | Done |
| Custom career requests with admin approval | Done |
| Custom interests that join future assessments once approved | Done |
| "My Requests" status tracking (Pending / Approved / Rejected) | Done |
| Quiz questions, options, scoring weights, responses and results in the database | Done |
| Django Admin at `/admin/` (including quiz management) | Done |
| Catalogue: 25 categories, 168 fields, 675 careers, ~500 skills | Done |
| Dockerfile, docker-compose, Jenkinsfile | Done |
| 56 automated tests | Done |

Deliberately **not** included: chatbot, paid APIs, machine-learning training, custom admin
dashboard, payments, social features. Keep the scope small until the demo is finished.

---

## 2. How the logic works

**Interest quiz** (`core/quiz.py`, data in `core/management/commands/quiz_data.py`):

```
area points   = Σ points from the chosen options
area possible = Σ of the best points available for that area in each answered question
area %        = round(points ÷ possible × 100)
```

Every answer choice carries explicit 1–5 points towards one or more areas and work styles.
Nothing is random and no percentage is invented. An area is **primary** when it reaches 50% and
is within 12 points of the best area (up to 3 areas); **secondary** areas are within 25 points of
the best and at least 35% (up to 3). If the best area is under 50%, the page shows *areas worth
exploring* and broader careers instead of forcing one answer. The scored areas are then converted
into ordinary 1–5 interest ratings, so the same career engine below does the matching.

**Career match** (`core/engine.py`):

```
points earned   = Σ (interest weight × student rating 1–5)
points possible = Σ (interest weight × 5)
match %         = round(points earned ÷ points possible × 100)
```

Each career has 3–5 linked interests with a weight of 1–5. The explanation lists the interests
that contributed (those rated 4 or 5). If a career has no linked interests yet, the engine does
not invent a number: the career is left out of the ranking and the page explains why.

**Skill gap**:

```
gap = max(0, required level − current level)
```

Both levels use the same 0–100 scale. A gap of 0 means the skill is already met.

**Roadmap**: every skill with a gap, sorted by the career's `priority` field (lower = learn first),
with the gap size and a short "why this order" note.

---

## 3. Project layout

```
manage.py
requirements.txt
Dockerfile, docker-compose.yml, entrypoint.sh, Jenkinsfile
.env.example, .gitignore, .dockerignore
skillpath/            project settings and root URLs
core/
  models.py           12 models (catalogue, student data, career and interest requests)
  catalogue.py        idempotent importer for the expanded catalogue
  quiz.py             scenario quiz scoring, interest areas and result building
  engine.py           matching, gap, roadmap and similar-career logic
  services.py         turns approved requests into official careers/interests
  views.py            all pages
  forms.py            registration, student request and admin review forms
  admin.py            Django Admin configuration
  tests.py            41 tests
  management/commands/seed_demo.py
  management/commands/import_catalogue.py
  management/commands/catalogue_data/   25 categories of catalogue data
  management/commands/seed_quiz.py      loads the 18-question interest quiz
  management/commands/quiz_data.py      15 interest areas, 7 work styles, 18 scenarios
templates/            base layout, auth pages, all core pages
static/css/style.css  theme on top of Bootstrap 5
```

---

## 4. Run it on Windows 11 (step by step)

### Step 1 — Install Python

1. Go to <https://www.python.org/downloads/windows/> and download **Python 3.12 (64-bit)**.
2. Run the installer and **tick “Add python.exe to PATH”** on the first screen.
3. Close and reopen PowerShell, then check:

```powershell
python --version
```

You should see `Python 3.12.x`. If it says "not found", reinstall and tick the PATH box.

### Step 2 — Install VS Code (optional but recommended)

Download from <https://code.visualstudio.com/> and install the **Python** extension.

### Step 3 — Open the project folder

```powershell
cd path\to\skillpath
code .
```

### Step 4 — Create a virtual environment and install packages

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks the activation script, run once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate again. You should see `(.venv)` at the start of your prompt.

### Step 5 — Create the database and load the catalogue

```powershell
python manage.py migrate
python manage.py seed_demo
python manage.py import_catalogue
python manage.py seed_quiz
```

`import_catalogue` loads the full expanded catalogue and is safe to run again.
`seed_quiz` loads or updates the 18-question interest quiz and is also safe to repeat. Run it
after `import_catalogue` so its areas can link to catalogue categories and interests.

### Step 6 — Create your admin account

```powershell
python manage.py createsuperuser
```

Choose a username, email and password. This account can open `/admin/`; students cannot.

### Step 7 — Start the site

```powershell
python manage.py runserver
```

Open <http://127.0.0.1:8000/> in your browser.

Demo student created by `seed_demo`: **student / skillpath123** (change or delete it before any real
deployment). Admin: the superuser you just created, at <http://127.0.0.1:8000/admin/>.

### Step 8 — Run the tests

```powershell
python manage.py test
```

You should see `Ran 56 tests ... OK`.

---

## 5. Try both student journeys

**Path A — “I know my career”**
Dashboard → *I know my career* → pick a career → **Choose** → rate skills → gap analysis → roadmap.

**Path B — “Help me discover my career”**
Dashboard → *Help me discover* → tick categories → 18 scenario questions (one per page, progress
bar, back button, answers saved after each step) → interest profile with primary and secondary
areas, work styles, matching fields and suggested careers → open a profile → choose → skills →
gaps → roadmap.

You can choose any career, even one that is not in your top matches, and change it later from the
careers page.

**Browsing the catalogue**
The careers page searches by name, filters by major category and by career field, and shows 24
careers per page. Every profile lists required skills, related interests, typical tasks, tools and
the usual education path, plus related careers in the same field.

**Missing career or interest?**
Careers page → **Request a career** → search first, explore similar careers, then submit the name.
Assessment page → **Other / Add your own interest** → submit up to five at a time.
Both kinds of request start as *Pending* and appear under **My requests** on the dashboard, where
the student sees *Approved* or *Rejected* and any reviewer note.

---

## 6. Django Admin

`/admin/` is the only admin area. It manages categories, fields, careers, interests, skills, the
interest weights and required skill levels, plus student records and recommendations.

To add a career:

1. Log in at `/admin/` as a superuser.
2. **Careers → Add career** — fill title, summary, description, tasks (one per line), tools.
3. Pick one or more **fields** (hold Ctrl/Cmd to select several).
4. In the same page, add **interest links** (interest + weight 1–5) and **skill links**
   (skill + required level + priority, where 1 is learned first).
5. Save, then take the assessment as a student to see it ranked.

### Reviewing student requests

**Career requests →** open a request. Choose the official category and career field, fill in the
summary and description (pre-filled from the student's text), optionally tick related interests and
required skills, set **Status** to *Approved*, and save. SkillPath creates the Career record (or
reuses one with the same name), marks the request Approved and links it to the new profile. Leave
the status *Pending* to keep it in the queue, or set *Rejected* to decline it. `Admin note` is
shown to the student.

**Interest requests →** open a request and set **Status** to *Approved*. The interest statement is
created (or an existing one with the same name is reused), so it appears in every future
assessment. Rejecting only changes the request status; nothing is added to the assessment.

Only interests linked to a career produce a match percentage. After approving a career, you can add
more interest weights or skill links in **Careers →** open the career.

### Managing the expanded catalogue

The catalogue holds 25 major categories, 168 career fields and 675 careers. It is all normal Django
data: **Major categories**, **Career fields** and **Careers** can be added, edited, searched,
filtered and deleted in `/admin/`. A career can belong to more than one field, and its skills,
interest weights, tools and education path are edited on the same page.

`python manage.py import_catalogue` loads the catalogue from
`core/management/commands/catalogue_data/`. It creates missing categories, fields, careers, skills
and interests, reuses existing records instead of duplicating them, and never overwrites an
existing career's description. Run it again after editing the data files; it reports how many
records were added.

### Managing the interest quiz

**Interest quiz → Questions** shows the 18 scenarios in order. Open one to edit its text and its
answer choices; each choice is scored on a separate page with **area points** and **style points**
(0–5). **Interest quiz → Areas** links each area to the catalogue categories and interest
statements used by the career engine. **Quiz sessions**, **Quiz answers** and **Area results** show
what students answered and how each area was scored, so every result can be audited.

To add a question, use **Questions → Add question**, give it an order number, add at least three
answer choices, and give every choice area points. `python manage.py seed_quiz` reloads the
shipped questions and is safe to run again, but it overwrites the seeded questions by slug — edit
brand-new questions in the admin if you do not want them changed.

Never give students `is_staff` or `is_superuser`.

---

## 7. Docker

```powershell
docker build -t skillpath .
docker run -p 8000:8000 -v skillpath-data:/data skillpath
```

Or with compose:

```powershell
docker compose up --build
```

Open <http://localhost:8000/>. The named volume `skillpath-data` keeps SQLite alive across restarts.
The container runs migrations, collects static files, seeds the catalogue and starts Gunicorn.

Useful environment variables (see `.env.example`):

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Required in production — long random string |
| `DJANGO_DEBUG` | `0` in production |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames/IPs |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | e.g. `http://YOUR_IP` if you use a proxy |
| `SQLITE_PATH` | Database file path; point it at the persistent volume |
| `SEED_DEMO` | `0` to skip seeding on container start |

---

## 8. Git and GitHub

This project is already a git repository with commit history. Check it with:

```bash
git log --oneline
git status
git show --stat HEAD
```

Set the name and email that will appear on your commits (once per machine):

```bash
git config user.name "Your Name"
git config user.email "you@example.com"
```

Day-to-day workflow:

```bash
git status                       # what changed
git add .                        # stage changes
git commit -m "Describe the change"
git push                         # upload to GitHub
```

If the repository has no remote yet, create an empty **private** repo on GitHub and connect it:

```bash
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/skillpath.git
git push -u origin main
```

`.gitignore` excludes `db.sqlite3`, `.env`, `.venv`, `staticfiles/`, `*.log` and `*.pid`, so no
secret or real student data is committed. Use a `.gitignore`d `.env` for local values and commit
`.env.example` instead.

---

## 9. Jenkins

1. Install Jenkins (Windows installer, or run it in WSL/Docker).
2. Install the **Git**, **Pipeline** and **SSH Agent** plugins.
3. New Item → **Pipeline** → Pipeline script from SCM → Git → your repository URL → branch `main`.
4. Save and click **Build Now**.

The `Jenkinsfile` runs five stages: **checkout → install dependencies → test (`check` + `test`) →
docker build → deploy to EC2**. On Windows agents, `sh` steps require Git Bash or WSL; if you only
have `cmd`, change `sh` to `bat` and activate with `.venv\Scripts\activate.bat`.

Deployment is skipped by default. To enable it, in the Jenkins job:

1. Add a **build parameter/boolean** `DEPLOY` and tick it for a release build.
2. Add `EC2_HOST` (the instance's public IP or DNS name) as a parameter or environment variable.
3. Add an **SSH username with private key** credential whose id is `skillpath-ec2` (the EC2 key pair).
4. Add a **Secret text** credential whose id is `skillpath-django-secret` holding a long random key
   (`openssl rand -hex 32`).

The deploy stage runs `scripts/deploy-ec2.sh`, which copies the built image to the server with
`docker save | ssh | docker load`, recreates the container on port 80 and prints the public URL.
The SQLite database lives in the `skillpath-data` volume, so redeploys keep the data.

---

## 10. AWS EC2 (only with approved access)

> **Cost warning:** EC2 and related AWS services are **not guaranteed to be free**. Free-tier
> eligibility and credits vary by account and region. Ask your instructor or university for AWS
> Academy / AWS Educate credits or an approved server, and review the price before starting
> anything billable. Never enable a service you have not been told you can use.

1. Launch an **Ubuntu 22.04/24.04 t2.micro** instance in your approved account.
2. Security group: allow **SSH (22)** from your IP only and **HTTP (80)** from anywhere. Do not open
   Jenkins, port 8000 or the database to the internet.
3. Connect:

```bash
ssh -i your-key.pem ubuntu@YOUR_PUBLIC_IP
```

4. Install Docker:

```bash
sudo apt update
sudo apt install -y docker.io
sudo usermod -aG docker ubuntu
newgrp docker
```

5. Copy the project to the server (or clone your private repo), then:

```bash
docker build -t skillpath .
docker volume create skillpath-data
docker run -d --name skillpath --restart unless-stopped \
  -p 80:8000 \
  -e DJANGO_DEBUG=0 \
  -e DJANGO_SECRET_KEY="$(openssl rand -hex 32)" \
  -e DJANGO_ALLOWED_HOSTS="YOUR_PUBLIC_IP" \
  -e SQLITE_PATH=/data/db.sqlite3 \
  -v skillpath-data:/data \
  skillpath
```

6. Create the admin account inside the container:

```bash
docker exec -it skillpath python manage.py createsuperuser
```

7. Open `http://YOUR_PUBLIC_IP/` and `http://YOUR_PUBLIC_IP/admin/`.

### Where does the IP address come from?

An IP address only exists once the site is running on a real server (EC2, a VPS, or your
university's host). Run this **on the server** to print it:

```bash
curl -s http://checkip.amazonaws.com
```

or read **Public IPv4 address** on the EC2 instance page in the AWS console, or run
`aws ec2 describe-instances --query "Reservations[].Instances[].[PublicIpAddress,State.Name]"`.

By default an EC2 public IP changes when the instance stops and starts. For a stable address the
teacher can bookmark, allocate an **Elastic IP** and associate it with the instance (free while
attached to a running instance); that Elastic IP is the number to hand in.

Security group must allow **HTTP 80** from anywhere for the IP to serve the site. If you only see a
timeout, the port is closed, not the app broken.

For HTTPS later, put Nginx or Caddy in front of the container and add the domain to
`DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`.

> The development preview inside the coding workspace is published at a **hostname**
> (`https://….freebuff.site/`), not at a bare IP. Only a machine you deploy to yourself (EC2/VPS)
> gives you an IP address to submit.

---

## 11. Demo script for the instructor (about 5 minutes)

1. Open the homepage, explain the purpose and the *Start Your Career Journey* button.
2. Log in as the demo student.
3. Show both paths on the dashboard: *I know my career* and *Help me discover my career*.
4. Path B: choose Technology & IT and Medical & Healthcare, answer the assessment.
5. Answer a few scenarios, use *Back* to change one answer, then finish. Show the primary and
   secondary interest areas, the score bars, the suggested careers and why each one matched.
6. Open a career profile: description, tasks, tools, required skills.
7. Choose the career, rate skills, show the gap table and summary numbers.
8. Open the roadmap, mark one step *In progress* and another *Completed*.
9. Log in to `/admin/` and show how a career, its interest weights and skill levels are managed,
   then approve a pending career request and show it appear in the catalogue.
10. Show the GitHub → Jenkins → Docker → AWS pipeline and explain each stage.

---

## 12. Accurate description for your report

> “SkillPath is a Django-based career discovery and skill-gap analysis web application. It uses a
> Python rule-based recommendation engine to compare student interests with career profiles, then
> compares self-assessed skills against career requirements to generate a suggested learning
> roadmap. The application is containerized with Docker and uses Jenkins for a basic CI/CD workflow,
> with deployment to AWS EC2 when approved hosting access is available.”

This wording is accurate: it does not claim generative AI or a trained machine-learning model.

---

## 13. Common problems

| Problem | Fix |
| --- | --- |
| `python` is not recognised | Reinstall Python and tick “Add python.exe to PATH”, then reopen the terminal |
| `Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `No such table` errors | Run `python manage.py migrate` |
| Empty career list | Run `python manage.py seed_demo` then `python manage.py import_catalogue` |
| New careers missing after an update | Run `python manage.py import_catalogue` |
| Styles missing in production | Run `python manage.py collectstatic` (the container does it automatically) |
| `DisallowedHost` on the server | Add the IP/domain to `DJANGO_ALLOWED_HOSTS` |
| Forgot admin password | `python manage.py changepassword admin` |
