# rag_fvg

Modulo RAG su Wikivoyage italiano per il Friuli Venezia Giulia.

## Fonti e licenze

- Testi: Wikivoyage italiano (dump 2026-11-01), licenza CC BY-SA.
- Confine del FVG (`dati/fvg_confine.geojson`): relazione OpenStreetMap 179296 (confine amministrativo della
  regione), scaricata una volta da Nominatim e semplificata con shapely (`simplify(0.005)`, da 34.093 a 317 vertici).
  (c) OpenStreetMap contributors, licenza ODbL (https://www.openstreetmap.org/copyright). Serve solo a decidere
  quali pagine senza regione dichiarata cadono nel FVG.
- Comuni del FVG (`dati/comuni_fvg.json`): elenco dei comuni (admin_level=8 dentro la relazione 179296) con punto
  rappresentativo (nodo admin_centre/label, altrimenti centro della relazione) e sigla della provincia (UD/PN/GO/TS,
  dal codice ISTAT), scaricato una volta da OpenStreetMap con l'API Overpass (`esplorazione/scarica_comuni.py`;
  nessuna rete durante l'ingestion). (c) OpenStreetMap contributors, licenza ODbL. Serve a dare coordinate e un
  dettaglio di posizione agli eventi regionali che citano un paese senza pagina (Osoppo, Cormons...).
