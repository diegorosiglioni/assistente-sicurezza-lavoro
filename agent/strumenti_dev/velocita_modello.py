"""Velocità di un modello in LM Studio: elaborazione del prompt e generazione, in token al secondo.

Due chiamate di prova (prompt corto e prompt di ~2100 token), sempre le stesse per poter confrontare
configurazioni e modelli. Usa l'endpoint /api/v0 di LM Studio, che restituisce anche le statistiche.

    python agent/strumenti_dev/velocita_modello.py NOME_MODELLO     (LM_STUDIO_URL, predefinito localhost:1234)
"""
import json, os, sys, time, urllib.request
modello = sys.argv[1]
def t(etichetta, contenuto, max_tok):
    body = {'model': modello, 'messages': [{'role': 'user', 'content': contenuto}], 'max_tokens': max_tok, 'temperature': 0}
    r = urllib.request.Request(os.getenv('LM_STUDIO_URL', 'http://localhost:1234') + '/api/v0/chat/completions', data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    t0 = time.time(); d = json.loads(urllib.request.urlopen(r, timeout=600).read()); tot = time.time() - t0
    u, s = d['usage'], d['stats']
    print(f"{etichetta}: totale {tot:.1f} s | prompt {u['prompt_tokens']} tok in {s['time_to_first_token']:.1f} s ({u['prompt_tokens']/s['time_to_first_token']:.0f} tok/s) | generati {u['completion_tokens']} tok a {s['tokens_per_second']:.1f} tok/s", flush=True)
t('corto', 'Scrivi un paragrafo di circa 150 parole sulla formazione dei lavoratori sulla sicurezza.', 200)
t('lungo', ' '.join(['Il datore di lavoro provvede alla formazione dei lavoratori secondo la normativa vigente.'] * 100) + ' Riassumi in 100 parole.', 150)
