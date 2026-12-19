"""Registra un telefono per le notifiche partendo dalla segnalazione (issue) aperta dall'app.
Accetta solo segnalazioni del proprietario del repository; salva in docs/iscrizioni.json."""
import datetime as dt, json, os, sys
from urllib.parse import urlparse

USCITA = os.path.join(os.path.dirname(__file__), "..", "docs", "iscrizioni.json")
SERVIZI = ("fcm.googleapis.com", "updates.push.services.mozilla.com", "web.push.apple.com",
           "push.services.mozilla.com", "notify.windows.com")

def esito(testo, ok):
    with open(os.environ.get("GITHUB_OUTPUT", "/dev/null"), "a") as f:
        f.write(f"ok={'true' if ok else 'false'}\nmessaggio={testo}\n")
    print(testo)

def main():
    ev = json.load(open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8"))
    issue, proprietario = ev["issue"], ev["repository"]["owner"]["login"]
    if issue["user"]["login"] != proprietario:
        return esito("Segnalazione ignorata: non arriva dal proprietario del repository.", False)
    try:
        sub = json.loads((issue.get("body") or "").strip())
        endpoint, chiavi = sub["endpoint"], sub["keys"]
        assert isinstance(chiavi.get("p256dh"), str) and isinstance(chiavi.get("auth"), str)
    except Exception:
        return esito("Il testo non contiene un'iscrizione valida: riprova dal pulsante dell'app.", False)
    host = urlparse(endpoint).hostname or ""
    if urlparse(endpoint).scheme != "https" or not any(host == s or host.endswith("." + s) for s in SERVIZI):
        return esito("Indirizzo di notifica non riconosciuto.", False)

    elenco = json.load(open(USCITA, encoding="utf-8")) if os.path.exists(USCITA) else []
    elenco = [x for x in elenco if x["endpoint"] != endpoint]
    nome = issue["title"].split("·", 1)[-1].strip() if "·" in issue["title"] else "telefono"
    elenco.append({"endpoint": endpoint, "keys": {"p256dh": chiavi["p256dh"], "auth": chiavi["auth"]},
                   "nome": nome, "aggiunta": dt.date.today().isoformat()})
    with open(USCITA, "w", encoding="utf-8") as f:
        json.dump(elenco, f, ensure_ascii=False, indent=1)
    esito("Telefono registrato per le notifiche ✅", True)

if __name__ == "__main__":
    main()
