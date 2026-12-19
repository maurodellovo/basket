# Basket Finale Emilia · Under 13 CSI Modena

App (GitHub Pages, cartella `docs/`) con partite, classifica e notifiche dei risultati del girone B "Della Bassa".

- Il portale CSI Live blocca i server di GitHub: la pagina del girone la scarica l'app **Automazioni** sul telefono
  (agli orari scelti o con il widget Aggiorna), la salva in `dati/girone.html` e avvia il workflow `aggiorna.yml`.
- `scripts/basket.py` legge quella pagina e scrive `docs/data.json`; `scripts/notifica.py` manda i risultati nuovi.
- Dati ufficiosi fino all'omologazione.
