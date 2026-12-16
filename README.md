# Generare-Imagini-Repetitive
Proiect IP

# Generare de imagini repetitive

Sistem care generează imagini personalizate pentru elemente repetitive (diplome, badge-uri etc.):

1. încarci o listă de câmpuri și valori dintr-un fișier **CSV** (de exemplu `NUME`, `NOTA`, `CLASA`);
2. alegi un **template** (imagine de fundal);
3. un fișier de configurare **JSON** spune ce text se scrie pe imagine și unde;
4. fiecare rând din CSV produce o imagine PNG nouă.

Există un singur program (`generator.py`). Tipul documentului (diplomă, badge, …) este dat de fișierul JSON pe care îl alegi.

---

## 1. Ce trebuie instalat (de la zero)

Ai nevoie de doar **două lucruri**: Python și biblioteca Pillow. Restul sunt opționale.

| Program | Obligatoriu? | La ce folosește |
|---------|--------------|-----------------|
| **Python 3.8 sau mai nou** | da | rulează programul |
| **Pillow** (bibliotecă Python) | da | desenează pe imagini |
| Un editor de text, ex. **Visual Studio Code** | recomandat | să editezi fișierele `.json` și `.py` cu culori și verificare de erori (merge și Notepad / TextEdit în mod text simplu) |
| Excel / LibreOffice Calc / Google Sheets | opțional | să creezi `studenti.csv` |


Fonturile sunt deja incluse în proiect (folderul `fonts/`), deci **nu** trebuie instalat niciun font și rezultatul arată la fel pe Windows și pe macOS.

### Windows

1. Intră pe <https://www.python.org/downloads/> și apasă **Download Python 3.x**. Rulează fișierul descărcat.
2. În prima fereastră a instalatorului **bifează „Add python.exe to PATH"** (jos), apoi apasă **Install Now**. Dacă uiți să bifezi, comanda `python` nu va fi găsită mai târziu.
3. Deschide **PowerShell**: apasă tasta Windows, scrie `PowerShell` și apasă Enter.
4. Verifică instalarea:
   ```
   python --version
   ```
   Trebuie să afișeze ceva de genul `Python 3.12.x`.
5. Instalează Pillow:
   ```
   python -m pip install pillow
   ```

### macOS

1. Intră pe <https://www.python.org/downloads/> și descarcă installerul pentru macOS. Deschide-l și urmează pașii (Continue → Agree → Install). (Alternativ, dacă ai Homebrew: `brew install python`.)
2. Deschide **Terminal**: apasă `Cmd + Space`, scrie `Terminal` și apasă Enter.
3. Verifică instalarea:
   ```
   python3 --version
   ```
4. Instalează Pillow:
   ```
   python3 -m pip install pillow
   ```
   Dacă primești eroarea `externally-managed-environment` (se întâmplă cu Python instalat prin Homebrew), creează un mediu virtual în folderul proiectului și instalează Pillow în el:
   ```
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install pillow
   ```
   De fiecare dată când deschizi un Terminal nou, rulează din nou `source .venv/bin/activate` înainte de a folosi programul.

> **Atenție:** pe macOS comenzile se scriu cu `python3`, pe Windows cu `python`. În restul documentului este scris `python`; pe Mac înlocuiește cu `python3`.

### Pregătirea folderului

1. Dezarhivează proiectul undeva ușor de găsit (de exemplu Desktop).
2. În PowerShell / Terminal intră în folderul proiectului. Cel mai simplu: scrie `cd ` (cu spațiu la final), apoi **trage folderul `generare_imagini` cu mouse-ul în fereastra terminalului** și apasă Enter.
3. Verifică dacă Pillow e instalat:
   ```
   python -c "import PIL; print(PIL.__version__)"
   ```

---

## 2. Utilizare

```
python generator.py configs/badge.json studenti.csv
python generator.py configs/diploma.json studenti.csv
```

Primul argument este configul (tipul documentului), al doilea este CSV-ul (dacă îl omiți, se folosește `studenti.csv`). Imaginile apar în `generated/<nume_config>/`, de exemplu `generated/badge/Ion Popescu.png`.

Opțiuni utile la testare:

| Opțiune | Efect |
|---------|-------|
| `--doar 2` | generează doar primele 2 rânduri |
| `--arata` | deschide imaginile pe ecran în loc să le salveze |
| `--grila` | desenează pe imagine o grilă cu coordonate (la fiecare 100 px), ca să afli ce `x` și `y` să pui în JSON |

Exemplu pentru poziționare: `python generator.py configs/badge.json studenti.csv --doar 1 --grila`

## 3. Fișierul CSV

Prima linie conține numele coloanelor. Exemplu (`studenti.csv`):

```csv
NUME,NOTA,CLASA
Ion Popescu,9.5,IX A
Maria Ionescu,8.7,IX B
```

- Poți avea orice coloane; configul folosește doar pe cele de care are nevoie.
- Merge cu separator `,` sau `;`, iar nota poate fi scrisă `9.5` sau `9,5`.
- Din Excel: **Salvare ca → CSV UTF-8**. Și varianta simplă „CSV" funcționează (literele ş/ţ cu sedilă sunt corectate automat în ș/ț).
- Rândurile complet goale sunt ignorate.

## 4. Fișierele de configurare (JSON)

Exemplu simplificat (`configs/badge.json`):

```json
{
    "imagine": "templates/Badge.png",
    "nume_fisier": "{NUME}",
    "constante": { "SCOALA": "NUMELE ȘCOLII", "AN_SCOLAR": "2026/2027" },
    "elemente": [
        { "text": "{NUME}", "x": 647, "y": 500, "marime": 62,
          "latime_max": 700, "aliniere": "centru", "aldin": true }
    ]
}
```

| Cheie | Rol |
|-------|-----|
| `imagine` | template-ul folosit pentru toate rândurile |
| `imagine_dupa_loc` + `loc_din` | în loc de `imagine`: template diferit în funcție de loc (vezi mai jos) |
| `nume_fisier` | cum se numește fișierul rezultat; `{NUME}` = valoarea din coloana NUME, `{_nr}` = numărul rândului |
| `constante` | valori fixe, folosite ca `{SCOALA}`; dacă există o coloană cu același nume în CSV, coloana are prioritate |
| `elemente` | lista de texte (și imagini) de pus pe template |

**Un element text**

| Cheie | Rol |
|-------|-----|
| `text` | ce se scrie; `{COLOANA}` se înlocuiește cu valoarea din CSV, ex. `"CLASA: {CLASA}"`. Dacă rezultatul e gol, nu se scrie nimic |
| `x`, `y` | poziția în pixeli, măsurată din colțul stânga-sus al imaginii |
| `aliniere` | `stanga`, `centru` sau `dreapta`: care parte a textului stă la `x` |
| `vertical` | `sus`, `mijloc` (implicit) sau `baza`: care parte a textului stă la `y` |
| `marime` | mărimea fontului |
| `latime_max` | *(opțional)* micșorează textul până încape în atâția pixeli (util la nume lungi) |
| `aldin` | *(opțional)* `true` pentru text îngroșat |
| `culoare` | *(opțional)* ex. `"black"` sau `"#5a4010"` |

**Un element imagine** (logo, emblemă): `"tip": "imagine"`, `"fisier"`, `x`, `y`, `latime_max`, `inaltime_max`, `"activ": true/false`. În `badge.json` există unul oprit (`activ: false`): pune logoul în `templates/logo.png` și schimbă în `true`.

### Diplome pe locuri

`configs/diploma.json` alege template-ul în funcție de loc:

```json
"loc_din": "NOTA",
"imagine_dupa_loc": {
    "1": "templates/Locul_1.png",
    "2": "templates/Locul_2.png",
    "3": "templates/Locul_3.png",
    "restul": "templates/Participare.png"
}
```

Locul se calculează din coloana `NOTA`: cea mai mare notă primește locul 1. **Notele egale primesc același loc** (9.5, 8.7, 8.7, 6.2 înseamnă locurile 1, 2, 2, 3). Dacă ai deja locul într-o coloană (ex. `LOC` cu valori 1, 2, 3…), pune `"loc_din": "LOC"` și `"loc_tip": "direct"`.

Pe diplome, `CONCURS` (denumirea concursului) și `DATA` sunt la `constante`, goale pentru moment. Completează-le în `configs/diploma.json` și vor apărea pe toate diplomele.

### Un document nou (adeverință, certificat etc.)

1. Pune imaginea în `templates/`.
2. Copiază `configs/badge.json` ca `configs/adeverinta.json` și schimbă `imagine` și `elemente`.
3. Folosește `--grila` ca să găsești coordonatele.
4. Rulează `python generator.py configs/adeverinta.json studenti.csv`.

Nu trebuie modificat codul.

## 5. Structura proiectului

```
generare_imagini/
├── generator.py        # programul (singurul fișier de cod)
├── studenti.csv        # datele de intrare
├── requirements.txt    # bibliotecile necesare (pillow)
├── configs/
│   ├── badge.json
│   └── diploma.json
├── templates/          # imaginile de fundal
├── fonts/              # Liberation Sans (licență liberă, inclusă)
└── generated/          # rezultatele (ignorat de git)
```

## 6. Probleme frecvente

| Mesaj / situație | Soluție |
|------------------|---------|
| `'python' is not recognized...` (Windows) | Python nu e în PATH: reinstalează și bifează „Add python.exe to PATH" |
| `command not found: python` (macOS) | Folosește `python3` |
| `No module named PIL` | Rulează `python -m pip install pillow` (pe Mac: `python3 -m pip ...`, în același mediu virtual dacă folosești unul) |
| `EROARE: În config apar câmpurile [...]` | Numele din `{...}` nu există în CSV. Verifică ortografia (se face diferență între majuscule și minuscule) |
| `EROARE: ... nu este un număr` | Valoare greșită în coloana de note (ex. text sau celulă goală) |
| `EROARE: '...json' nu este un JSON valid` | Lipsește o virgulă / acoladă sau ai pus virgulă după ultimul element |
| Textul nu e unde vrei | Rulează cu `--grila` și ajustează `x` / `y` |
| Diacriticele din CSV apar greșit | Salvează CSV-ul ca **CSV UTF-8** |

## 7. Note

- `templates/Badge.png` a fost editat față de imaginea originală: am scos textul „EST. XXXX" din baza scutului ca să încapă anul școlar.
- Textul de pe panglica badge-ului este drept, deși panglica are o curbură ușoară. Pentru un nume de școală foarte lung, textul se micșorează automat.
- Fontul inclus este Liberation Sans (licență SIL OFL, în `fonts/LICENTA_Liberation.txt`).
