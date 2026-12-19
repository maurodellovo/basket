"""Pubblica in docs/vapid.json la parte PUBBLICA della chiave delle notifiche (presa dal segreto PUSH),
così l'app può iscriversi di nuovo con la stessa chiave dopo un reset."""
import json, os

USCITA = os.path.join(os.path.dirname(__file__), "..", "docs", "vapid.json")

def main():
    segreto = os.environ.get("PUSH", "").strip()
    if not segreto:
        print("Segreto PUSH non impostato"); return
    voci = json.loads(segreto)
    voce = voci[0] if isinstance(voci, list) else voci
    dati = {"pub": voce["pub"], "principale": voce.get("sub", {}).get("endpoint", "")}
    vecchi = json.load(open(USCITA)) if os.path.exists(USCITA) else None
    if vecchi != dati:
        json.dump(dati, open(USCITA, "w"), indent=1)
        print("vapid.json aggiornato")

if __name__ == "__main__":
    main()
