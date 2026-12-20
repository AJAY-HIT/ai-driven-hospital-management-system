# Dayward · AI-Driven Hospital Management System

Local appointment scheduling and demand forecasting for a fictional outpatient clinic. Each of three departments has 16 half-hour slots per day. A single SQLite transaction prevents conflicts for both the department and the patient. Only preassigned demo IDs are accepted.

## Run locally

With Python 3.12 in a virtual environment, run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python -m uvicorn app:app --reload
```

Open [the planner](http://127.0.0.1:8000) or [the FastAPI reference](http://127.0.0.1:8000/docs). Book a General visit at 09:00. Switch to Dental and try the same patient and time. A conflict should be reported. Return to General to cancel the original booking.

## What the model learns

A separate random forest per department estimates typical daily visits from the weekday using 52 synthetic weeks. The last eight weeks are held out chronologically for mean absolute error (visits per day). The model is then retrained on all synthetic weeks. Current bookings are displayed separately and never used to fit the model.

The dashboard includes appointment counts, open capacity, utilization and a seven-day forecast. There is no patient diagnosis, treatment advice or real-world demand validation. This local prototype has no sign-in or production access controls. Never use real patient data. The generated clinic.sqlite file stays on your device.

Run `python -m unittest -v` to test scheduling constraints, cancellation and forecasting. The JavaScript interface has no build step.

## Community and license

[How to contribute](CONTRIBUTING.md) · [Report a security concern](SECURITY.md) · [MIT license](LICENSE)
