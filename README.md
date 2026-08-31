# AI Smart City Complaint Management

This version adds the requested **email workflow** to the original AI Smart City project.

## New workflow

Citizen -> complaint + image + email -> AI classification -> government email (image attached) -> government resolves complaint -> resolution message -> citizen email.

## New features
- Citizen email field
- Complaint email sent to the configured government email
- Uploaded complaint image attached to the government email
- Citizen submission confirmation email
- Government complaint management screen
- Status: Submitted / In Progress / Resolved / Rejected
- Resolution message required when resolving
- Automatic resolution email to the citizen
- Existing AI agents, GIS map and ML analytics remain available
- Existing SQLite databases are automatically upgraded with the new columns

## Run in VS Code

Open the project folder in VS Code and run:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Email setup (Gmail)

The application uses Gmail SMTP. Do not put your normal Gmail password in the code.

1. Turn on 2-Step Verification for the Gmail account used to send emails.
2. Create a Google **App Password** for that account.
3. Copy `.env.example` to a local file or set these Windows environment variables in the terminal:

```powershell
$env:SMTP_EMAIL="yourgmail@gmail.com"
$env:SMTP_APP_PASSWORD="your16characterapppassword"
$env:GOVERNMENT_EMAIL="smartcityproject26@gmail.com"
```

Then run:

```powershell
python -m streamlit run app.py
```

For a permanent Windows setup, add the same variables through **System Properties -> Environment Variables**. Never commit the password to GitHub.

## GitHub safety

`.env`, `smart_city.db`, uploaded images and model files are ignored by `.gitignore`. Do not commit email passwords or API keys.

## Project structure

```text
AI_Smart_City/
├── app.py
├── config.py
├── database.py
├── email_service.py
├── requirements.txt
├── .env.example
├── agents/
├── cv/
├── ml/
├── data/
├── models/
└── uploads/
```


## Email configuration
1. Copy `.env.example` to `.env`.
2. In `.env`, set `SMTP_EMAIL` to the Gmail address used by the application.
3. Create a Gmail App Password and put it in `SMTP_APP_PASSWORD`. Do not use your normal Gmail password.
4. Set `GOVERNMENT_EMAIL` to the same Gmail address if you want one account to both receive complaint notifications and send citizen emails.
5. Install dependencies with `python -m pip install -r requirements.txt`.
6. Run with `python -m streamlit run app.py`.

When a government user changes a complaint to **Resolved** and enters a resolution message, the app automatically sends that resolution message to the citizen email saved with the complaint.
