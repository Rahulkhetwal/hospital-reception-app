# Hospital Reception App

## Local Run
```bash
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

Demo: recep/1234

## Render Deploy
1. Push to GitHub
2. Connect to Render.com
3. Select Web Service → Python → Connect repo
4. Build: `./build.sh`
5. Start: `gunicorn app:app`
6. Auto-deploy!

## Features
- Patient register/search
- Token billing
- Dashboard stats
- Print receipts
- SQLite database

Ready for production!

