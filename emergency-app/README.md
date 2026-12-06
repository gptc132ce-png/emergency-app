# AI Emergency Assistance & Resource Finder

## Run
```
python -m venv venv
venv\Scripts\activate        (Windows)
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000  (location works on localhost or HTTPS only)
Admin dashboard: http://127.0.0.1:5000/admin
Classifier accuracy for your report: `python classifier.py`

## Deploy on Render (free, HTTPS)
- Build command: pip install -r requirements.txt
- Start command: gunicorn app:app
- Env vars: PYTHON_VERSION=3.12.3, ADMIN_PASSWORD=<your password>
