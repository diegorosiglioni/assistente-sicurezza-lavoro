# data/registro/: Registro della formazione (dati fittizi)

**Proprietaria:** Federica.

Script che genera il registro SQLite con **almeno 15 dipendenti**: nome, mansione, attrezzature
utilizzate, corsi svolti (tipo, data di svolgimento, validità in anni). Deve comprendere casi
**in regola**, **scaduti** e **in scadenza** (entro 60 giorni), e almeno un caso di **nome ambiguo**
(due dipendenti con lo stesso cognome) per i casi di prova.

Il database generato **non** è versionato: si rigenera con lo script.
