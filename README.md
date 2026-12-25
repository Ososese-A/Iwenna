# Iwenna

Iwenna looks at public sources every weekday, finds companies and open jobs worth a look, and tells
you what to do about each one, step by step. A built-in AI reads each one on your own computer, so
nothing is sent to an AI company and there is nothing to pay.

- **Companies**: firms in Nigeria that won a World Bank contract that is still running, and US
  companies that write about old or manual systems in their yearly SEC report.
- **Open jobs**: open World Bank notices in Nigeria, and software ones in the rest of Africa.

## Set it up on Windows

You need Windows 10 or 11, 16 GB of memory and about 15 GB of free space.

1. Get the code. If you do not have Git, download the ZIP from GitHub and unzip it.

   ```powershell
   git clone https://github.com/Ososese-A/Iwenna.git
   cd Iwenna
   ```

2. Run the setup. It installs Python, Node.js, MongoDB and the AI engine if they are missing, and
   Windows may ask you to allow each one.

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\setup.ps1
   ```

3. Start Iwenna. It opens at http://localhost:5050, where you make your login.

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\start.ps1
   ```

4. In **Settings**, download a model. The large one (5.6 GB) sorts better. The small one (2.7 GB)
   is lighter. You can have both and switch whenever you like.
5. Also in **Settings**, press **Look now**. The first updates take up to an hour, because there are hundreds of
   leads and the AI reads at most 120 at a time. After about three runs only new ones are left.

To run it every weekday at 7:00 without opening anything:

```powershell
powershell -ExecutionPolicy Bypass -File .\schedule.ps1 -At 07:00
```

The computer has to be on, and you have to be signed in to Windows. If it was off at that time, the
run starts when it is back on. Turn it off with `.\schedule.ps1 -Remove`.

## What to do every day

Open **Today**. It shows up to three companies to contact, who to follow up and up to two jobs that
Umaemi could apply for. Open one and do what the green box says. There is one step at a time:

1. Find a phone number or email. The searches are filled in.
2. Send the message that is written for you.
3. Wait. Iwenna tells you after five days if you should write again.
4. When they reply, ask the questions, show a small demo and send a short offer.
5. If they say yes, take a first payment and start.

**How it works** explains where the money comes from and what Umaemi can sell. The names, dates and
links behind a lead are under **Official details**.

## Get a new version

Close the Iwenna window first, then:

```powershell
git pull https://github.com/Ososese-A/Iwenna.git main
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

When the code is newer than the website, the start runs the setup first. That takes a minute or two.

Your leads, login, models and `.env` stay as they are. Leads from the first version are read once
more, up to 120 in each update, so that they get a plain sentence.

## Turn on the daily email

Iwenna sends through the Gmail account that `contact@umaemi.com` is connected to.

1. Turn on 2-Step Verification for that Google account.
2. Make an app password at https://myaccount.google.com/apppasswords. It has 16 letters.
3. Open `.env` in the Iwenna folder. Put the Gmail address after `MAIL_USERNAME=` and the app
   password after `MAIL_PASSWORD=`.
4. Start Iwenna again and press **Send a test email** in Settings.

`.env` stays on your computer and Git ignores it. Never share it.

## Everyday commands

Run these in the `iwenna_back` folder.

| What | Command |
| --- | --- |
| Look for new leads | `venv\Scripts\flask --app main daily-run` |
| Back up | `venv\Scripts\flask --app main backup` |
| Bring back a backup | `venv\Scripts\flask --app main restore ..\iwenna_data\backups\FILE` |
| New password | `venv\Scripts\flask --app main reset-password` |

Every run also saves a backup in `iwenna_data\backups` and keeps the newest 14.

## When something is wrong

- **The page is empty**: get the newest code, start Iwenna again and press Ctrl+F5 in the browser.
- **"MongoDB is not answering"**: open PowerShell as administrator and run `Start-Service MongoDB`.
- **"The AI engine is not installed"**: run `winget install --id ggml.llamacpp --exact`, open a new
  PowerShell window and start Iwenna again. If it is still not found, run `where.exe llama-server`
  and put that path after `LLAMA_SERVER=` in `.env`, with `/` instead of `\`.
- **The computer is slow during a run**: choose the small model, or lower `AI_MAX_READS` in `.env`.
- **A source failed**: Settings and the email say which one and why. The next run tries again
  and picks up what was missed.

## How a score is made

Open a lead to see where each point came from. The main parts are how well the work fits what
Umaemi offers, the time left, how new it is and how many contracts the company has. A small contract
only gets fewer points, and is never left out. After you act on or skip three leads of one kind, your own
choices move that kind up or down by at most 10 points.

The AI only sorts a lead, picks an offer from a fixed list, copies a phrase and says the work in
plain words. A phrase that is not
word for word in the source is thrown away. Company, date, amount and link come straight from the
source.

## The code

```
iwenna_back/       Flask
  app/sources/     one file per source, each a subclass of Source_base
  app/services/    the daily run, the AI, scoring, email, export, backup
  app/models/      one file per MongoDB collection
  app/routes/      the API
  app/utils/       small functions with no database or network
  bruno/           the API as a Bruno collection
iwenna_front/      React
```

To add a source, write one `Source_base` subclass and list it in `app/sources/__init__.py`.

To change the code, start `python main.py` in `iwenna_back` and `npm run dev` in `iwenna_front`. The
tests need MongoDB, and use their own temporary database:

```powershell
cd iwenna_back
venv\Scripts\python -m pip install -r requirements-dev.txt
venv\Scripts\python -m pytest
cd ..\iwenna_front
npm ci
npm test
```

World Bank data is used under CC BY 4.0. The AI models are Qwen3.5 abliterated builds under
Apache 2.0.
