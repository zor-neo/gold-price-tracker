# Gold Tracker GUI

A small Tkinter application for recording gold purchases and displaying gold
spot prices per gram and Myanmar tikal.

## Price sources

The app uses these keyless sources first:

- Gold API for keyless, real-time USD gold spot prices.
- ExchangeRate-API's keyless open endpoint for MMK and THB conversion.

The fallback is free and requires no API key. Its gold price is real-time, but
its currency conversion rates update daily. ExchangeRate-API requires
attribution: <https://www.exchangerate-api.com>.

If either keyless request fails, the app falls back to a configured
MetalpriceAPI key.

## Setup

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Create the MySQL database and table using `schema.sql`, then configure database
settings in `.env`.

Run the canonical application:

```powershell
python extended.py
```

`mainLogic.py` and `minimal.py` remain as compatibility launchers.

Run tests:

```powershell
python -m unittest discover -s tests -v
```
