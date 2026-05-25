# Secure RAG PDF Anonymizer - V1

POC d'anonymisation de PDF en français avant insertion dans un pipeline RAG sécurisé.

## Objectif

Ce service permet de traiter des PDF texte ou image/scannés afin de produire :

- un PDF anonymisé ;
- un fichier de debug lisible ;
- une sortie ZIP contenant les deux fichiers.

Le but est d'éviter d'insérer des données personnelles directement dans une base vectorielle RAG.

## Architecture V1

```text
PDF texte ou image
        ↓
Extraction texte PyMuPDF
        ↓
OCR Tesseract si nécessaire ou forcé
        ↓
Détection PII avec Presidio + spaCy FR + regex custom
        ↓
Anonymisation texte
        ↓
Génération d'un PDF anonymisé
        ↓
ZIP final avec PDF + debug_report.txt

