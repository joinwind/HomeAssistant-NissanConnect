# Passaggio di consegne: fork NissanConnect con patch per Qashqai e-POWER

🇬🇧 English version: [HANDOFF.en.md](HANDOFF.en.md)

Questo file serve a chi (persona o altro assistente) riprende il lavoro senza la cronologia delle conversazioni. È pubblico: non contiene indirizzi, credenziali, numeri di telaio né posizioni. Quei dettagli stanno nelle note locali del proprietario.

Ultimo aggiornamento: 2026-12-19.

## Obiettivo

L'integrazione Home Assistant `dan-r/HomeAssistant-NissanConnect` (EU, installata con HACS) dava pochi dati su una **Nissan Qashqai J12 2025 e-POWER** (l'API la chiama `GASOLINE` / `ICE`, `canGeneration` "C1A_HS EVO", gateway "AVN"). Il lavoro è stato:

1. fare funzionare e ampliare l'integrazione per quest'auto;
2. proporre ogni miglioria upstream con una PR separata;
3. tenere un ramo del fork con tutto il codice, installabile da HACS;
4. documentare l'API per gli altri sviluppatori.

Il proprietario scrive in italiano. Le PR, i commit e la documentazione pubblica sono in inglese.

## Rami e PR

Il ramo predefinito del fork (`joinwind/HomeAssistant-NissanConnect`) è **`joinwind-custom`**: contiene la 0.10.0 di upstream, tutte le PR sotto e le aggiunte locali. In HACS si aggiunge il fork come repository personalizzato (categoria Integrazione).

| PR (verso dan-r) | Ramo del fork | Contenuto |
|---|---|---|
| 175, 176, 177 | | fuse in upstream (stato "sconosciuto" delle serrature, `state_class`, refresh dopo errore di posizione) |
| 180 | `fix/qashqai-renumbered-services` | rileva posizione, serrature, clacson/luci e viaggi con i **numeri di servizio rinumerati** (874, 886, 883, 891) |
| 181 | `feat/health-status` | pressioni gomme da `health-status` |
| 182 | `feat/vehicle-status-main` (sul fork `feat/vehicle-status`) | finestrini, serrature per porta, autonomia olio da `vehicle-status` |
| 183 | `feat/restrictions` | limiti di velocità, coprifuoco, aree (`gfc_restrictions`) |
| 184 | `feat/last-notification` | orario dell'ultima notifica |
| 185 | `feat/warning-lamps` | spie del cruscotto e cofano |
| 186 | `docs/nissan-eu-api` | `docs/nissan-eu-api.md`: server, numeri di servizio, endpoint |
| 170, 111 | (altri autori) | PR di altri: Leaf 2026 (170), Patrol Y63 (111, in conflitto) |

Stato al 2026-12-19: 180–186 aperte, controlli automatici superati dove sono partiti, nessuna revisione del manutentore. Le aggiunte locali non ancora proposte (statistiche viaggi estese, chilometraggio del tagliando, sensore stato clima, orari di aggiornamento) stanno solo in `joinwind-custom`; il proprietario ha detto "non ora" per proporle.

### Come le PR evitano conflitti tra loro

Il proprietario non vuole fare rebase. Ogni PR parte da `origin/main` e inserisce il suo codice in **punti diversi** degli stessi file: attributi iniziali su righe distinte, blocchi `try:` separati in `fetch_all`, metodi nuovi in posti diversi, traduzioni inserite su chiavi diverse, classi in punti diversi. Prima di pubblicare si prova la fusione a coppie e tutte insieme con `git merge-tree --write-tree`. Se aggiungi una PR, scegli un punto d'inserimento che nessuna delle altre usa e rifai la prova.

### Commit e PR

- Trailer dei commit: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`; le descrizioni delle PR finiscono con `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
- Le descrizioni dicono con onestà cosa è stato provato e cosa no, e hanno una sezione **Tests** con il file dei test e quanti sono. Lo stile si controlla con `ruff check .`.
- Prima di una pubblicazione (PR, commenti, push di rami nuovi) si mostra la bozza al proprietario e si aspetta il sì.

## Il codice

`custom_components/nissan_connect/`:
- `kamereon/kamereon.py`: client API. `Vehicle.__init__` legge i servizi dichiarati dall'auto e imposta `self.features`; `fetch_all` chiama i vari `fetch_*`, ciascuno protetto da `try` perché un errore non fermi gli altri. Le funzioni opzionali dipendono da `Feature` (in `kamereon_const.py`).
- `sensor.py`, `binary_sensor.py`: entità; la creazione delle entità avviene solo se il dato esiste (`is not None`).
- `translations/en.json`, `it.json`: nomi delle entità (chiave `translation_key`).

Convenzioni da mantenere: uno stato mancante è "sconosciuto", mai un valore finto (per esempio "bloccata"); i metodi `fetch_*` che sono opzionali non devono interrompere il resto.

### Numeri di servizio rinumerati (il punto chiave)

Le auto recenti dichiarano numeri nuovi (800–900) invece dei vecchi. Quelli giusti, ricavati dalle stringhe dell'app MyNISSAN 4.0.0: 874 posizione, 878 blocco/sblocco e stato serrature, 883 clacson e luci, 886 controllo stato, 891 storico viaggi, 884/893/894 coprifuoco/zona/velocità. **866, 871 e 875 NON sono quelli** (versioni vecchie della 180 e la PR 111 li usavano per errore). La tabella completa è in `docs/nissan-eu-api.md`.

La Qashqai **non dichiara** 882, 907, 922, 896: quindi niente clima né avvio da remoto. L'ho verificato anche con un `hvac-start` di tipo `cancel`, spedito una volta con l'ok esplicito del proprietario: risposta 403.

### Dati disponibili su quest'auto

Posizione, serrature e porte, finestrini, cofano, pressioni gomme (in millibar), autonomia olio, spie (18), limiti, notifiche, storico viaggi (giorno, mese, anno), temperatura interna (aggiornata solo quando l'auto si sveglia), chilometri e tagliando. **Non disponibili:** clima/motore da remoto, scadenza servizi, data del tagliando (404), costi per viaggio (servono i prezzi impostati nell'app), riepiloghi trimestrali (errore 400), carica (non è un'auto elettrica). `co2Saving` nello storico non è affidabile.

## Sul Home Assistant del proprietario

Dettagli di accesso (indirizzo, chiave SSH, id della voce di configurazione) sono nelle note locali e non qui. Procedura che ha funzionato:

1. L'utente SSH (BusyBox) non è root: i file si scrivono con `sudo tee`. `/config` è un collegamento.
2. **Prima di toccare i file, fare una copia** in una cartella di backup sotto `/config` e confrontare con `cmp` i file scritti.
3. Il **ricarico della voce di configurazione non ricarica il codice Python**: per cambiare codice o il file di dashboard (`.storage/lovelace.*`) serve un **riavvio completo** di Home Assistant. La chiamata `homeassistant.restart` risponde 502 (normale); si aspetta con un controllo di `/manifest.json` (circa 45 s più 60–80 s).
4. Per provare un endpoint si inserisce una **sonda temporanea** in `kamereon.py`, si riavvia, si legge il log del core (filtro per il nome della sonda), si **ripristina il file originale** (verificato con `cmp`) e si riavvia di nuovo. Nei log si scrivono solo nomi di campi, stati e numeri.
5. Gli aggiornamenti HACS dell'integrazione sovrascrivono le patch; con il fork come repository personalizzato questo non succede, ma un aggiornamento di upstream va riunito a mano in `joinwind-custom`.

### Dashboard

La scheda "Auto" della dashboard "Casa 2026" è generata da uno script locale (`dashboard_auto.py`, fuori da questo repository, nella cartella di lavoro del proprietario): legge un JSON della dashboard, sostituisce la vista `auto` e scrive il nuovo JSON. Prima di scrivere sul file live si confronta il file attuale con l'ultimo installato.

## Regole di sicurezza e privacy (vincolanti)

- **Nessun comando che scrive sull'auto** senza ok esplicito per quella azione: niente blocco/sblocco, avvio motore, clima, ricarica. Clacson e luci sono stati provati con il permesso e funzionano.
- Non interrogare lo store degli abbonamenti (chiamate POST verso un server di pagamenti) né gli endpoint di accessi e abbinamento (utenti delegati, chiave digitale, scollegamento, cancellazione dati).
- Mai nei log né in pubblico: numero di telaio, identificativi dei moduli (ivi/ivc/IMEI/SIM), posizioni, indirizzi, testi delle notifiche, email, password. L'endpoint del fuso orario restituisce la posizione dell'auto. In un caso una sonda l'ha scritta nel log; la riga resta nel log di Home Assistant e il log non va condiviso.
- L'APK dell'app si analizza solo in modo statico, non si esegue e non si scarica da siti di terze parti: il file lo fornisce il proprietario. Nella documentazione pubblica vanno solo numeri, nomi e percorsi, mai codice dell'app.
- Gli effetti esterni (PR, commenti, push) richiedono l'ok del proprietario per ciascuno.

## Test automatici

Ogni PR 180–185 ha il suo file in `tests/` (`test_renumbered_services.py`, `test_tyre_pressure.py`, `test_vehicle_status.py`, `test_restrictions.py`, `test_last_notification.py`, `test_warning_lamps.py`). Usano dati inventati e le risposte che abbiamo visto, mai dati personali, e non usano la rete.

Come farli girare in locale:
1. Servono **Python 3.14** e le dipendenze di `requirements.test.txt` (`pytest-homeassistant-custom-component`, che richiede Python 3.14; con la 3.13 non si installa). Con `uv`: `uv venv --python 3.14 .venv`, poi `uv pip install -r requirements.test.txt`.
2. `python -m pytest -q tests/`. Dura circa un secondo.
3. In alcuni ambienti (sandbox) **si blocca** il test `tests/test_kamereon.py::test_car_command_is_sent_on_a_new_connection`, perché apre una porta di rete locale. Si salta con `--deselect tests/test_kamereon.py::test_car_command_is_sent_on_a_new_connection`; sui controlli di GitHub gira normalmente.
4. Su `joinwind-custom` il test `test_area_attributes_do_not_expose_positions` è saltato apposta: questo ramo tiene posizione e indirizzo delle zone come attributi, le PR no.

Ogni nuova funzione va con i suoi test, in un file nuovo (così non nascono conflitti con le altre PR).

## Cose pendenti e idee

- Seguire le PR 180–186 e le risposte del manutentore (il proprietario incolla i commenti). PR 163 (altro autore) è in conflitto con 181 e 182.
- Proporre le aggiunte locali non ancora inviate, una PR per voce, con lo stesso metodo senza conflitti (rinviato dal proprietario).
- Possibili aggiunte alla documentazione (186): riepiloghi trimestrali assenti, sotto-funzioni dei servizi senza dati aggiuntivi.
- Non fatto per scelta: pulsanti di blocco/sblocco (servizio 878 dichiarato), invio destinazione all'auto (880).
- Il dato delle spie è visto solo con tutte spente: il percorso "acceso" e il significato di `oilPressureSwitch` (vale 1 con tutto a posto) non sono confermati.

## Dove sono le cose

- Questo repository, ramo `joinwind-custom`: codice completo e questo file.
- `docs/nissan-eu-api.md`: server, numeri di servizio, endpoint, formato dei dati e consigli per provare in sicurezza.
- Cartella locale del proprietario (fuori dal repository): generatore della dashboard, copie dei file in uso, appunti con gli accessi.
