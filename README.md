# Intelligent Clinical Support (base version)

Enter adult patient vitals; rule-based alerts rank patients by risk.

## Run
    pip install -r requirements.txt
    python app.py
Open http://127.0.0.1:5000

## Structure
- app.py: rules, validation, database, routes
- templates/index.html: web page

## Limits
Demo only. Thresholds are illustrative and not clinically validated. No login or
encryption, so do not enter real patient data. The allergy check matches text only
and does not know drug families (e.g. penicillin vs amoxicillin).
