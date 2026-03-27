# 🥗 FitAI — AI-Powered Personalized Diet Planner

A full-stack Django web app that generates personalized 7-day diet plans using Google Gemini AI and sends daily email notifications at 8 AM.

## Features
- AI-generated 7-day diet plan (Monday to Sunday)
- South Indian, North Indian, Chinese-Indian cuisine rotation
- No meal repeats within the same week
- Daily fruit included every day
- Email notification at 8 AM with that day's diet plan
- Real-time greeting (Good Morning / Afternoon / Evening / Night)
- Responsive dark UI with glassmorphism design
- User registration with secure password storage

## Tech Stack
- **Backend:** Django 4.x, Python 3.12
- **AI:** Google Gemini API (gemini-2.5-flash)
- **Email:** Django SMTP (Gmail)
- **Scheduler:** APScheduler (8 AM IST daily)
- **Frontend:** Tailwind CSS, Plus Jakarta Sans
- **Database:** SQLite

## Setup

1. Clone the repo:
```
git clone https://github.com/YOUR_USERNAME/FitAI.git
cd FitAI
```

2. Install dependencies:
```
pip install -r requirements.txt
```

3. Create `.env` file:
```
SECRET_KEY=your-secret-key
GEMINI_API_KEY_1=your-gemini-key
EMAIL_HOST_USER=your-gmail@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

4. Run migrations:
```
py -3 manage.py migrate
```

5. Start server:
```
py -3 manage.py runserver
```

## Environment Variables
| Variable | Description |
|----------|-------------|
| `GEMINI_API_KEY_1` | Google Gemini API key from aistudio.google.com |
| `EMAIL_HOST_USER` | Gmail address for sending notifications |
| `EMAIL_HOST_PASSWORD` | Gmail App Password (16 chars) |

> ⚠️ Never commit your `.env` file — it contains sensitive credentials.
