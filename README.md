# Community Safety Board

Flask app where residents report incidents, confirm others' reports and mark them resolved.

## Run locally
    pip install -r requirements.txt
    python app.py        # open http://localhost:5000

## Deploy on Render
1. Push all these files to the ROOT of a GitHub repo (app.py and requirements.txt at top level).
2. Render > New > Web Service > connect the repo.
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `gunicorn app:app`
5. Root Directory: leave blank.
6. Optional env var: SECRET_KEY = any long random text.

Note: the free plan stores data in a temporary file, so reports reset on redeploy/restart.
