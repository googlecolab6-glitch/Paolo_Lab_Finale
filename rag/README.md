# rag_fvg

Modulo RAG su Wikivoyage italiano per il Friuli Venezia Giulia.

## Fonti e licenze

- Testi: Wikivoyage italiano (dump 2026-11-01), licenza CC BY-SA.
- Confine del FVG (`dati/fvg_confine.geojson`): relazione OpenStreetMap 179296 (confine amministrativo della
  regione), scaricata una volta da Nominatim e semplificata con shapely (`simplify(0.005)`, da 34.093 a 317 vertici).
  (c) OpenStreetMap contributors, licenza ODbL (https://www.openstreetmap.org/copyright). Serve solo a decidere
  quali pagine senza regione dichiarata cadono nel FVG.
