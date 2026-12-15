"""Prova sulle domande doppie (15/12): cerca_normativa diretta, senza agente, sulla domanda doppia e sulle sue metà.

Prova osservativa, non una misura con criterio fissato prima: serve a vedere se una sola ricerca con la domanda
intera porta tra i primi 5 gli articoli di tutte e due le parti. Senza filtri, k=5, soglia e reranker come nel
.env dell'host. Commento dei risultati in retrieval/docs/valutazione-ricerca.md, §8.4.

Uso dall'host (servizi accesi, variabili del retrieval su 127.0.0.1, vedi il README di retrieval/):
    PYTHONPATH="$PWD" python retrieval/valutazione/domande_doppie_ricerca.py <file.json>
"""

import json
import sys

from retrieval.search import cerca_normativa

# Le tre domande doppie, ciascuna seguita dalle sue metà (la terza non è stata divisa: la domanda intera basta).
DOMANDE = [
    "Il datore di lavoro può delegare la valutazione dei rischi? E chi elegge il rappresentante dei lavoratori per la sicurezza?",
    "Il datore di lavoro può delegare la valutazione dei rischi?",
    "Chi elegge il rappresentante dei lavoratori per la sicurezza?",
    "Ogni quanto va fatta la visita medica periodica e chi nomina il medico competente?",
    "Ogni quanto va fatta la visita medica periodica?",
    "Chi nomina il medico competente?",
    "Quali sono gli obblighi del preposto e quali sanzioni rischia se non li rispetta?",
]


def main(percorso: str) -> None:
    risultati = []
    for domanda in DOMANDE:
        esito = cerca_normativa(domanda, k=5)
        # Si tengono solo i campi utili a leggere la prova (il testo dei frammenti è nell'indice).
        trovati = [
            {"posizione": i, "punteggio": r["punteggio"], "fonte": r["fonte"], "rubrica": r["articolo_rubrica"]}
            for i, r in enumerate(esito["risultati"], 1)
        ]
        risultati.append({"domanda": domanda, "errore": esito["errore"], "risultati": trovati})
        print(f"\n=== {domanda}")
        if esito["errore"]:
            print("  ERRORE:", esito["errore"])
        for t in trovati:
            print(f"  {t['posizione']}. {t['punteggio']:.3f}  {t['fonte']}  ({t['rubrica']})")
    with open(percorso, "w", encoding="utf-8", newline="\n") as f:
        json.dump(risultati, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main(sys.argv[1])
