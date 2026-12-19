"""Legge la pagina del girone CSI salvata dal telefono (dati/girone.html, la carica l'app Automazioni)
e scrive docs/data.json con partite e classifica. Elenca in NOVITA i risultati comparsi da poco.

Il sito CSI blocca i server di GitHub: qui non si scarica niente, si legge solo il file salvato."""
import datetime as dt, json, os, re
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup

QUI = os.path.dirname(__file__)
PAGINA = os.path.join(QUI, "..", "dati", "girone.html")
USCITA = os.path.join(QUI, "..", "docs", "data.json")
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

RIGA = re.compile(r"(\d{2})/(\d{2})/(\d{2})\s+(\d{1,2}:\d{2})\s+(\d{6,9})\s+(.+?)\s+(\d{6,9})\s+(.+?)\s+(\d+|-)\s+(\d+|-)$")

def leggi(html):
    pezzi = testo_righe(html)
    piatto = " ".join(pezzi)
    partite, fase, g = [], "", 0
    # le partite: unisco i pezzi a gruppi partendo da ogni data
    tokens = pezzi
    i = 0
    while i < len(tokens):
        t = tokens[i]
        m_f = re.fullmatch(r"(Andata|Ritorno)", t, re.I)
        if m_f:
            fase = m_f.group(1).capitalize()
        m_g = re.fullmatch(r"(?:Giornata\s*)?(\d{1,2})\s*(?:ª|°)?\s*(?:Giornata)?", t, re.I)
        if m_g and re.search(r"giornata", t, re.I):
            g = int(m_g.group(1))
        if re.fullmatch(r"\d{2}/\d{2}/\d{2}", t) or re.match(r"\d{2}/\d{2}/\d{2}\s+\d{1,2}:\d{2}", t):
            blocco = " ".join(tokens[i:i + 10])
            m = RIGA.match(blocco.split(" | ")[0])
            if not m:
                # prova a chiudere il blocco alla prima coppia di punteggi
                m = re.match(r"(\d{2})/(\d{2})/(\d{2})\s+(\d{1,2}:\d{2})\s+(\d{6,9})\s+(.+?)\s+(\d{6,9})\s+(.+?)\s+(\d+|-)\s+(\d+|-)(?:\s|$)", blocco)
            if m:
                gg, mm, aa, ora, _, casa, _, osp, pc, po = m.groups()
                partite.append({
                    "fase": fase or "Andata", "g": g, "data": f"20{aa}-{mm}-{gg}", "ora": ora,
                    "casa": breve(casa), "ospite": breve(osp),
                    "pc": int(pc) if pc.isdigit() else None, "po": int(po) if po.isdigit() else None,
                })
        i += 1
    # numerazione giornate per il selettore: n = 1..10 (andata poi ritorno)
    for p in partite:
        p["n"] = p["g"] + (100 if p["fase"] == "Ritorno" else 0)
    return partite, piatto

def classifica_da(html):
    """Tabella della classifica: righe con nome squadra seguito da 7 numeri (Pt PG V P PF PS DIFF)."""
    soup = BeautifulSoup(html, "html.parser")
    righe = []
    for tr in soup.find_all("tr"):
        celle = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
        celle = [c for c in celle if c]
        numeri = [c for c in celle if re.fullmatch(r"[-+]?\d+", c)]
        nomi = [c for c in celle if not re.fullmatch(r"[-+]?\d+", c)]
        if nomi and len(numeri) >= 7:
            n = [int(x) for x in numeri[-7:]]
            righe.append({"squadra": breve(nomi[-1]), "fc": fuori_classifica(nomi[-1]),
                          "pt": n[0], "g": n[1], "v": n[2], "p": n[3], "pf": n[4], "ps": n[5], "diff": n[6]})
    return righe

def campi_da(piatto, squadre):
    """Campo di casa di ogni squadra (la pagina li elenca per squadra, non per partita)."""
    campi = {}
    for s in squadre:
        m = re.search(re.escape(s) + r"[^|]{0,80}?(Pala[^,|]{2,40}|Palestra[^,|]{2,50}|Comunale[^,|]{0,30})\s*,?\s*((?:Via|Viale|Piazza|V\.le)[^,|]{2,50})?", piatto, re.I)
        if m:
            campi[s] = ", ".join(x.strip() for x in m.groups() if x)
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
    partite, piatto = leggi(html)
    classifica = classifica_da(html)
    if not partite or not classifica:
        raise SystemExit(f"Pagina non riconosciuta: {len(partite)} partite, {len(classifica)} righe di classifica")
    campi = campi_da(piatto, sorted({p["casa"] for p in partite}))
    for p in partite:
        p["campo"] = campi.get(p["casa"], "")

    dati = {"girone": "Under 13 · girone B della Bassa", "comitato": "CSI Modena", "fonte": FONTE,
            "partite": partite, "classifica": classifica}
    sostanza = lambda d: json.dumps({k: d.get(k) for k in ("partite", "classifica")}, sort_keys=True)
    cambiato = sostanza(dati) != sostanza(vecchio)
    dati["aggiornato"] = adesso if cambiato or not vecchio.get("aggiornato") else vecchio["aggiornato"]
    dati["controllato"] = adesso
    json.dump(dati, open(USCITA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(partite)} partite, {len(classifica)} squadre in classifica, cambiato: {cambiato}")

    # risultati nuovi rispetto al file precedente
    chiave = lambda p: (p["fase"], p["g"], p["casa"], p["ospite"])
    prima = {chiave(p): (p.get("pc"), p.get("po")) for p in vecchio.get("partite", [])}
    novita = [p for p in partite if p["pc"] is not None and vecchio and prima.get(chiave(p)) != (p["pc"], p["po"])]
    f = os.environ.get("NOVITA")
    if f:
        json.dump(novita, open(f, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Risultati nuovi: {len(novita)}")

if __name__ == "__main__":
    main()
