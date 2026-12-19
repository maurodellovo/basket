"""Manda una notifica Web Push all'app Basket.

Chiave per firmare: dal segreto PUSH ({"sub":..., "d":..., "pub":...}, creato dall'app la prima volta).
Destinatari: l'iscrizione nel segreto PUSH più quelle registrate in docs/iscrizioni.json.
Modi: PROVA=true (prova), CONFERMA=<endpoint> (conferma a un telefono appena iscritto),
altrimenti i risultati nuovi elencati nel file NOVITA."""
import json, os, sys
from pywebpush import webpush, WebPushException

ISCRIZIONI = os.path.join(os.path.dirname(__file__), "..", "docs", "iscrizioni.json")

def main():
    segreto = os.environ.get("PUSH", "").strip()
    if not segreto:
        print("Segreto PUSH non impostato: nessuna notifica"); return
    voci = json.loads(segreto)
    voci = voci if isinstance(voci, list) else [voci]
    chiave = voci[0]["d"]
    destinatari = {v["sub"]["endpoint"]: v["sub"] for v in voci if v.get("sub")}
    if os.path.exists(ISCRIZIONI):
        for x in json.load(open(ISCRIZIONI, encoding="utf-8")):
            destinatari[x["endpoint"]] = {"endpoint": x["endpoint"], "keys": x["keys"]}

    if os.environ.get("CONFERMA"):
        e = os.environ["CONFERMA"]
        destinatari = {e: destinatari[e]} if e in destinatari else {}
        titolo, righe = "Basket", ["Notifiche attive su questo telefono ✅"]
    elif os.environ.get("PROVA") == "true":
        titolo, righe = "Basket · prova", ["Le notifiche funzionano ✅"]
    else:
        f = os.environ.get("NOVITA", "")
        novita = json.load(open(f, encoding="utf-8")) if f and os.path.exists(f) else []
        if not novita:
            print("Nessun risultato nuovo"); return
        righe = [f"{p['casa']} {p['pc']}-{p['po']} {p['ospite']} · {p['g']}ª {p['fase'][:1]}" for p in novita]
        titolo = "🏀 Nuovo risultato" if len(righe) == 1 else f"🏀 {len(righe)} nuovi risultati"

    dati = json.dumps({"title": titolo, "body": "\n".join(righe), "url": "./#partite"}, ensure_ascii=False)
    inviate = 0
    for sub in destinatari.values():
        try:
            webpush(subscription_info=sub, data=dati, vapid_private_key=chiave,
                    vapid_claims={"sub": "mailto:noreply@github.com"}, ttl=86400)
            inviate += 1
        except WebPushException as e:
            stato = getattr(e.response, "status_code", None)
            print(f"Invio non riuscito ({stato}): se è 404 o 410 quel telefono va registrato di nuovo")
    print(f"Notifica '{titolo}' inviata a {inviate} di {len(destinatari)} dispositivi")
    if destinatari and not inviate:
        sys.exit(1)

if __name__ == "__main__":
    main()
