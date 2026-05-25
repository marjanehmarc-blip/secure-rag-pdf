# V2 - Architecture anonymisation PDF FR

## Objectifs

La V2 améliore deux points majeurs de la V1 :

1. réduction des faux positifs ;
2. conservation de la structure des PDF texte.

## Pipeline cible

```text
PDF
 ↓
Extraction texte ou OCR
 ↓
Détection hybride
   ├─ Regex métier
   ├─ Presidio / spaCy
   └─ GLiNER
 ↓
Filtrage par seuil et entités autorisées
 ↓
Anonymisation ou pseudonymisation
 ↓
Sortie PDF
   ├─ PDF texte : redaction visuelle sur PDF original
   └─ PDF image : fallback V1 pour le moment
