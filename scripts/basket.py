"""Legge la pagina del girone CSI salvata dal telefono (dati/girone.html, la carica l'app Automazioni)
e scrive docs/data.json con partite e classifica. Elenca in NOVITA i risultati comparsi da poco.

Il sito CSI blocca i server di GitHub: qui non si scarica niente, si legge solo il file salvato."""
import datetime as dt, json, os, re
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup

QUI = os.path.dirname(__file__)
PAGINA = os.path.join(QUI, "..", "dati", "girone.html")
USCITA = os.path.join(QUI, "..", "docs", "data.json")
PROVVISORI = os.path.join(QUI, "..", "dati", "provvisori.json")  # risultati dati a mano, finché il portale non li pubblica
FONTE = "https://live.centrosportivoitaliano.it/26/Pallacanestro/Emilia-Romagna/Modena/C36577/G288716-b-della-bassa/"
ME = "Finale Emilia"

# nomi brevi per le squadre del girone
BREVI = {
    "BASKET FINALE EMILIA": "Finale Emilia",
    "CIRCOLO POLISPORTIVA CAMPOGALLIANO": "Campogalliano",
    "PALLACANESTRO TEAM MEDOLLA": "Medolla",
    "ARCI SOLIERA": "Soliera",
    "MODENA BASKET": "Modena Basket",
}

def breve(nome):
    n = re.sub(r"\(\s*F\.?\s*C\.?\s*\)", "", nome)
    n = re.sub(r"\b(A\.?S\.?D\.?|A\.?P\.?S\.?|S\.?S\.?D\.?|S\.?R\.?L\.?)\s*$", "", n.strip(), flags=re.I).strip(" .-")
    for k, v in BREVI.items():
        if n.upper().startswith(k):
            return v
    return n

def fuori_classifica(nome):
    return bool(re.search(r"\(\s*F\.?\s*C\.?\s*\)", nome))

def testo_righe(html):
    """La pagina come elenco di pezzi di testo, in ordine."""
    soup = BeautifulSoup(html, "html.parser")
    return [t.strip() for t in soup.get_text("\n").split("\n") if t.strip()]

DATA = re.compile(r"(\d{2})/(\d{2})/(\d{2})")
ORA = re.compile(r"\d{1,2}:\d{2}")
PUNTI = re.compile(r"\d+|-")
NUM = re.compile(r"-?\d+")

def leggi(t):
    """Calendario: 'Andata giornata N', poi per ogni gara data, ora, casa, ospite, punti casa, punti ospite."""
    partite, fase, g, i = [], "", 0, 0
    fine = t.index("Classifica") if "Classifica" in t else len(t)
    while i < fine:
        m = re.fullmatch(r"(Andata|Ritorno)\s+giornata\s+(\d+)", t[i], re.I)
        if m:
            fase, g = m.group(1).capitalize(), int(m.group(2)); i += 1; continue
        d = DATA.fullmatch(t[i])
        if g and d and i + 3 < fine and ORA.fullmatch(t[i + 1]):
            gg, mm, aa = d.groups()
            # i punti possono mancare del tutto (gara non ancora giocata)
            ha_punti = i + 5 < fine and PUNTI.fullmatch(t[i + 4]) and PUNTI.fullmatch(t[i + 5])
            pc, po = (t[i + 4], t[i + 5]) if ha_punti else ("-", "-")
            partite.append({"fase": fase, "g": g, "n": g + (100 if fase == "Ritorno" else 0),
                            "data": f"20{aa}-{mm}-{gg}", "ora": t[i + 1],
                            "casa": breve(t[i + 2]), "ospite": breve(t[i + 3]),
                            "pc": int(pc) if pc.isdigit() else None, "po": int(po) if po.isdigit() else None})
            i += 6 if ha_punti else 4; continue
        i += 1
    return partite

def classifica_da(t):
    """Dopo 'Classifica' e le intestazioni fino a 'DIFF': gruppi di 9 (# squadra Pt PG V P PF PS DIFF)."""
    if "DIFF" not in t:
        return []
    i, righe = t.index("DIFF") + 1, []
    while i + 8 < len(t) and t[i].isdigit() and all(NUM.fullmatch(x) for x in t[i + 2:i + 9]):
        n = [int(x) for x in t[i + 2:i + 9]]
        righe.append({"squadra": breve(t[i + 1]), "fc": fuori_classifica(t[i + 1]),
                      "pt": n[0], "g": n[1], "v": n[2], "p": n[3], "pf": n[4], "ps": n[5], "diff": n[6]})
        i += 9
    return righe

def campi_da(t):
    """Squadre iscritte: nome, 'Colori:', colori, 'Giorno e Ora:', giorno, palestra con indirizzo."""
    campi = {}
    for i, x in enumerate(t):
        if x == "Giorno e Ora:" and i + 2 < len(t) and i >= 3 and t[i - 2] == "Colori:":
            campi[breve(t[i - 3])] = re.sub(r"\s+\d{5}\s+", ", ", t[i + 2]).replace('"', "")
    return campi

def main():
    adesso = dt.datetime.now(ZoneInfo("Europe/Rome")).strftime("%Y-%m-%dT%H:%M")
    vecchio = json.load(open(USCITA, encoding="utf-8")) if os.path.exists(USCITA) else {}
    if not os.path.exists(PAGINA):
        print("Pagina del girone non ancora caricata dal telefono")
        if vecchio:
            vecchio["controllato"] = adesso
            json.dump(vecchio, open(USCITA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return
    html = open(PAGINA, encoding="utf-8").read()
    t = testo_righe(html)
    partite = leggi(t)
    classifica = classifica_da(t)
    if not partite or not classifica:
        raise SystemExit(f"Pagina non riconosciuta: {len(partite)} partite, {len(classifica)} righe di classifica")
    campi = campi_da(t)
    for p in partite:
        p["campo"] = campi.get(p["casa"], "")

    # risultati provvisori: valgono solo se il portale non ha ancora il punteggio
    provv = json.load(open(PROVVISORI, encoding="utf-8")) if os.path.exists(PROVVISORI) else []
    per_classifica = {r["squadra"]: r for r in classifica}
    usati = 0
    for x in provv:
        for p in partite:
            if (p["fase"], p["g"], p["casa"], p["ospite"]) == (x["fase"], x["g"], x["casa"], x["ospite"]) and p["pc"] is None:
                p["pc"], p["po"], p["provv"] = x["pc"], x["po"], True
                usati += 1
                for sq, fatti, subiti in ((p["casa"], x["pc"], x["po"]), (p["ospite"], x["po"], x["pc"])):
                    r = per_classifica.get(sq)
                    if not r:
                        continue
                    r["g"] += 1; r["pf"] += fatti; r["ps"] += subiti; r["diff"] = r["pf"] - r["ps"]
                    if fatti > subiti: r["v"] += 1; r["pt"] += 2
                    else: r["p"] += 1
    if usati:
        classifica.sort(key=lambda r: (-r["pt"], -r["diff"], -r["pf"]))
    print(f"Risultati provvisori usati: {usati}")

    dati = {"girone": "Under 13 · girone B della Bassa", "comitato": "CSI Modena", "fonte": FONTE,
            "partite": partite, "classifica": classifica, "provvisori": usati}
    sostanza = lambda d: json.dumps({k: d.get(k) for k in ("partite", "classifica")}, sort_keys=True)
    cambiato = sostanza(dati) != sostanza(vecchio)
    dati["aggiornato"] = adesso if cambiato or not vecchio.get("aggiornato") else vecchio["aggiornato"]
    dati["controllato"] = adesso
    json.dump(dati, open(USCITA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(partite)} partite, {len(classifica)} squadre in classifica, cambiato: {cambiato}")

    # risultati nuovi rispetto al file precedente
    chiave = lambda p: (p["fase"], p["g"], p["casa"], p["ospite"])
    prima = {chiave(p): (p.get("pc"), p.get("po")) for p in vecchio.get("partite", [])}
    novita = [p for p in partite if p["pc"] is not None and not p.get("provv") and vecchio and prima.get(chiave(p)) != (p["pc"], p["po"])]
    f = os.environ.get("NOVITA")
    if f:
        json.dump(novita, open(f, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Risultati nuovi: {len(novita)}")

if __name__ == "__main__":
    main()
