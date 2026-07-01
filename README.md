# elkadakwerken.nl

Statisch informatieplatform over dakwerken en dakbedekking. Gebouwd met een Python-generator (Jinja2 + Markdown), geen framework, geen build-tooling nodig buiten Python.

## Structuur

    build.py              generator
    content/
      kennisbank/         kennisbankartikelen (markdown + front matter)
      nieuws/             nieuwsartikelen
      pages/              losse paginas (over, contact, privacy, cookies)
    templates/            jinja2 templates + svg
    static/               css en afbeeldingen
    dist/                 output (wordt gegenereerd, niet in git)

## Lokaal bouwen

    pip install -r requirements.txt
    python build.py

Output komt in `dist/`. Lokaal bekijken:

    cd dist && python -m http.server 8000

## Deploy via Cloudflare Pages

1. Repository naar GitHub pushen.
2. In Cloudflare Pages een project koppelen aan de repo.
3. Build-instellingen:
   - Build command: `pip install -r requirements.txt && python build.py`
   - Build output directory: `dist`
   - Python-versie: zet environment variable `PYTHON_VERSION` op `3.11` of hoger.
4. Domein `elkadakwerken.nl` koppelen onder Custom domains.

## Content toevoegen

Een nieuw artikel is een markdown-bestand met front matter in `content/kennisbank/` of `content/nieuws/`. Bestaande bestanden dienen als voorbeeld voor de velden. Na toevoegen opnieuw `python build.py` draaien; Cloudflare doet dit automatisch bij elke push.

## Video

YouTube laadt via een click-to-load facade (youtube-nocookie). Er worden geen third-party cookies geplaatst voordat een bezoeker zelf op afspelen klikt. Daarom is een cookiebanner niet nodig; het cookiebeleid documenteert dit.
