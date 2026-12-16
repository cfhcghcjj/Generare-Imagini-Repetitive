"""Generare de imagini repetitive.

Pentru fiecare rând dintr-un fișier CSV se creează o imagine nouă,
pornind de la un template (imagine de fundal) și de la un fișier de
configurare JSON care spune ce text se scrie și unde.

Exemple:
    python generator.py configs/badge.json studenti.csv
    python generator.py configs/diploma.json studenti.csv
    python generator.py configs/badge.json studenti.csv --doar 2 --grila
"""
import argparse
import csv
import io
import json
import re
import sys
from functools import lru_cache
from pathlib import Path
from string import Formatter

from PIL import Image, ImageDraw, ImageFont

# Folderul proiectului (în care se află generator.py). Toate căile din
# configurări sunt relative la el, deci merge la fel pe Windows și macOS.
DIR = Path(__file__).resolve().parent
FONT_NORMAL = DIR / "fonts" / "LiberationSans-Regular.ttf"
FONT_ALDIN = DIR / "fonts" / "LiberationSans-Bold.ttf"

ORIZONTAL = {"stanga": "l", "centru": "m", "dreapta": "r"}
VERTICAL = {"sus": "a", "mijloc": "m", "baza": "s"}


class Eroare(Exception):
    """Eroare 'normală' (date greșite), afișată simplu, fără traceback."""


# ---------------------------------------------------------------- citire date

def gaseste_cale(cale):
    """Caută fișierul așa cum a fost scris, apoi relativ la folderul proiectului."""
    cale = Path(cale)
    for varianta in (cale, DIR / cale):
        if varianta.exists():
            return varianta
    raise Eroare(f"Nu găsesc fișierul '{cale}'.")


def citeste_config(cale):
    cale = gaseste_cale(cale)
    try:
        with open(cale, encoding="utf-8-sig") as fisier:
            return json.load(fisier)
    except json.JSONDecodeError as e:
        raise Eroare(f"'{cale.name}' nu este un JSON valid (linia {e.lineno}): {e.msg}")


def citeste_csv(cale):
    """Citește CSV-ul. Acceptă UTF-8 (cu sau fără BOM) și Windows-1250,
    separator ',' sau ';' (Excel în română salvează adesea cu ';')."""
    octeti = gaseste_cale(cale).read_bytes()
    text = None
    for codare in ("utf-8-sig", "cp1250"):
        try:
            text = octeti.decode(codare)
            if codare == "cp1250":
                # Windows-1250 are doar ş/ţ cu sedilă; în română se scriu cu virgulă: ș/ț
                text = text.translate(str.maketrans("ŞşŢţ", "ȘșȚț"))
            break
        except UnicodeDecodeError:
            continue
    if not text or not text.strip():
        raise Eroare("Fișierul CSV este gol.")

    prima_linie = text.splitlines()[0]
    separator = ";" if prima_linie.count(";") > prima_linie.count(",") else ","

    randuri = []
    for rand in csv.DictReader(io.StringIO(text), delimiter=separator):
        curat = {(k or "").strip(): (v or "").strip()
                 for k, v in rand.items() if k is not None and isinstance(v, (str, type(None)))}
        if any(curat.values()):          # ignor rândurile complet goale
            randuri.append(curat)
    if not randuri:
        raise Eroare("Fișierul CSV nu conține niciun rând de date.")
    return randuri


def campuri_din(text):
    """Numele din acolade: 'CLASA: {CLASA}' -> ['CLASA']."""
    return [nume for _, nume, _, _ in Formatter().parse(text) if nume]


def verifica_campuri(config, randuri):
    """Verifică, înainte de generare, că toate {CAMPURILE} din config există."""
    disponibile = set(randuri[0]) | set(config.get("constante", {})) | {"_nr"}
    necesare = set(campuri_din(config.get("nume_fisier", "")))
    for element in config.get("elemente", []):
        necesare |= set(campuri_din(element.get("text", "")))
    lipsa = sorted(necesare - disponibile)
    if lipsa:
        raise Eroare(
            f"În config apar câmpurile {lipsa}, dar nu există ca coloane în CSV "
            f"(coloane găsite: {sorted(randuri[0])}) și nici la 'constante'."
        )


# ------------------------------------------------------------ alegerea imaginii

def numar(rand, coloana, nr_rand):
    try:
        return float(rand[coloana].replace(",", "."))
    except (KeyError, ValueError):
        raise Eroare(f"Rândul {nr_rand} din CSV: valoarea din coloana '{coloana}' "
                     f"nu este un număr ('{rand.get(coloana, '')}').")


def calculeaza_locuri(config, randuri):
    """Locul fiecărui rând. Valori egale => același loc (ex: 9.5, 8.7, 8.7, 6.2 -> 1, 2, 2, 3)."""
    coloana = config["loc_din"]
    valori = [numar(r, coloana, i + 2) for i, r in enumerate(randuri)]
    if config.get("loc_tip", "clasament") == "direct":    # coloana conține chiar locul
        return [int(v) for v in valori]
    distincte = sorted(set(valori), reverse=True)           # cea mai mare valoare = locul 1
    return [distincte.index(v) + 1 for v in valori]


def alege_imagine(config, loc):
    if "imagine" in config:
        return config["imagine"]
    mapare = config["imagine_dupa_loc"]
    return mapare.get(str(loc), mapare["restul"])


# ------------------------------------------------------------------- desenare

@lru_cache(maxsize=None)
def font(aldin, marime):
    cale = FONT_ALDIN if aldin else FONT_NORMAL
    try:
        return ImageFont.truetype(str(cale), marime)
    except OSError:
        raise Eroare(f"Nu pot deschide fontul '{cale}'. Folderul 'fonts' trebuie să fie lângă generator.py.")


def deseneaza_text(desen, element, date):
    text = element["text"].format(**date)
    if not text.strip():
        return                                   # câmp gol -> nu scriem nimic
    aldin = element.get("aldin", False)
    marime = element.get("marime", 40)
    latime_max = element.get("latime_max")

    if latime_max:                               # micșorează textul până încape
        while marime > 10 and desen.textlength(text, font=font(aldin, marime)) > latime_max:
            marime -= 1

    ancora = (ORIZONTAL[element.get("aliniere", "stanga")]
              + VERTICAL[element.get("vertical", "mijloc")])
    desen.text((element["x"], element["y"]), text,
               fill=element.get("culoare", "black"),
               font=font(aldin, marime), anchor=ancora)


def lipeste_imagine(img, element):
    """Pentru logo/emblemă: o scalează să încapă și o centrează pe (x, y)."""
    if not element.get("activ", True):
        return
    cale = DIR / element["fisier"]
    if not cale.exists():
        print(f"   (sar peste imaginea '{element['fisier']}': nu există)")
        return
    logo = Image.open(cale).convert("RGBA")
    scala = min(element["latime_max"] / logo.width, element["inaltime_max"] / logo.height)
    logo = logo.resize((int(logo.width * scala), int(logo.height * scala)), Image.LANCZOS)
    img.paste(logo, (element["x"] - logo.width // 2, element["y"] - logo.height // 2), logo)


def deseneaza_grila(img):
    """Linii la fiecare 100 px, cu coordonate - ajută la găsirea lui x și y."""
    desen = ImageDraw.Draw(img)
    mic = font(False, max(14, img.width // 90))
    for x in range(0, img.width, 100):
        desen.line([(x, 0), (x, img.height)], fill="#ff000070", width=1)
        desen.text((x + 3, 3), str(x), fill="red", font=mic)
    for y in range(0, img.height, 100):
        desen.line([(0, y), (img.width, y)], fill="#0000ff70", width=1)
        desen.text((3, y + 3), str(y), fill="blue", font=mic)


def creeaza_imagine(config, cale_imagine, date, cu_grila):
    cale = DIR / cale_imagine
    if not cale.exists():
        raise Eroare(f"Nu găsesc imaginea template '{cale_imagine}'.")
    img = Image.open(cale).convert("RGBA")
    desen = ImageDraw.Draw(img)
    for element in config["elemente"]:
        if element.get("tip", "text") == "imagine":
            lipeste_imagine(img, element)
        else:
            deseneaza_text(desen, element, date)
    if cu_grila:
        deseneaza_grila(img)
    return img.convert("RGB")


# --------------------------------------------------------------------- program

def nume_sigur(nume, folosite):
    """Scoate caracterele interzise în nume de fișiere; evită duplicatele."""
    baza = re.sub(r'[\\/:*?"<>|]+', "", nume).strip() or "imagine"
    final, n = baza, 2
    while final.lower() in folosite:
        final = f"{baza}_{n}"
        n += 1
    folosite.add(final.lower())
    return final


def ruleaza(args):
    config = citeste_config(args.config)
    randuri = citeste_csv(args.csv)
    verifica_campuri(config, randuri)
    if "imagine_dupa_loc" in config:
        locuri = calculeaza_locuri(config, randuri)
    else:
        locuri = [None] * len(randuri)

    if args.doar:
        randuri, locuri = randuri[:args.doar], locuri[:args.doar]

    iesire = DIR / "generated" / Path(args.config).stem
    if not args.arata:
        iesire.mkdir(parents=True, exist_ok=True)

    folosite = set()
    for nr, (rand, loc) in enumerate(zip(randuri, locuri), start=1):
        # constantele pot fi suprascrise de coloane cu același nume din CSV
        date = {**config.get("constante", {}), **rand, "_nr": nr}
        img = creeaza_imagine(config, alege_imagine(config, loc), date, args.grila)

        if args.arata:
            img.show()
            print(f"[{nr}/{len(randuri)}] afișat")
        else:
            nume = nume_sigur(config.get("nume_fisier", "imagine_{_nr}").format(**date), folosite)
            cale = iesire / f"{nume}.png"
            img.save(cale)
            print(f"[{nr}/{len(randuri)}] {cale.relative_to(DIR)}")


def main():
    # Consolele vechi de Windows pot refuza diacriticele; nu vrem să crape din asta.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Generare de imagini repetitive din CSV + template.")
    parser.add_argument("config", help="fișierul JSON, ex: configs/badge.json")
    parser.add_argument("csv", nargs="?", default="studenti.csv",
                        help="fișierul CSV (implicit: studenti.csv)")
    parser.add_argument("--doar", type=int, metavar="N", help="generează doar primele N rânduri (pentru teste)")
    parser.add_argument("--arata", action="store_true", help="deschide imaginile în loc să le salveze")
    parser.add_argument("--grila", action="store_true", help="desenează o grilă cu coordonate (ajută la poziționare)")
    try:
        ruleaza(parser.parse_args())
    except Eroare as e:
        print(f"EROARE: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
