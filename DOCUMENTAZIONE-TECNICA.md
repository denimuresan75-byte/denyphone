# Denyphone 2 — Documentazione tecnica

Documento per il programmatore che deve leggere, mantenere o modificare l'app.

Ideata da Denisa Muresan, centralinista e formatrice, presidente di UICI Prato.

## 1. Cos'è

Denyphone 2 è un simulatore di centralino per formare centralinisti, anche non vedenti.

Ha due modalità:
- **Esercitazioni da soli**: base guidata e avanzata. Chi chiama è simulato dall'app, con sintesi vocale o testo.
- **Esercitazione dal vivo**: i corsisti di una classe si telefonano davvero, con la voce, da dispositivi diversi.

Il centralino simulato è quello di un Comune. Il numero del centralino è 0, e gli uffici hanno gli interni 100 e da 201 a 214.

Requisiti fondamentali, da non rompere:
- accessibilità totale con TalkBack, VoiceOver, NVDA e JAWS
- contrasto AAA, cioè almeno 7:1 per il testo e almeno 3:1 per i bordi dei controlli
- parole mai spezzate a capo
- testo ingrandibile fino al 300%

## 2. Dove si trova

| Cosa | Dove |
|---|---|
| App pubblicata | https://denimuresan75-byte.github.io/denyphone/ |
| Codice sorgente | https://github.com/denimuresan75-byte/denyphone |
| Hosting | GitHub Pages, ramo `main`, cartella radice |

Per pubblicare un aggiornamento basta fare push su `main`: GitHub Pages aggiorna il sito in circa un minuto.

Quando si cambia `index.html`, va cambiato anche il nome della cache in `sw.js` (`denyphone-vN`), così i dispositivi prendono subito la versione nuova.

## 3. File

| File | Contenuto |
|---|---|
| `index.html` | Tutta l'app in un solo file, circa 2200 righe: HTML, CSS e JavaScript, senza build |
| `sw.js` | Service worker: prima la rete, poi la cache se la rete manca |
| `manifest.webmanifest` | Manifest della PWA, con il nome "Denyphone 2" |
| `icon-192.png`, `icon-512.png` | Icone |
| `.nojekyll` | Disattiva Jekyll su GitHub Pages |
| `test/` | Prove automatiche con Playwright e una finta PeerJS: vedi il capitolo 12 |

Dipendenza esterna, una sola: **PeerJS 1.5.4**.

Si carica da jsdelivr. Se jsdelivr non risponde, l'app prova unpkg e poi cdnjs.

Il codice QR lo genera un codificatore scritto apposta, dentro `index.html`: modalità byte, correzione M, versioni da 1 a 10.

## 4. Architettura

### 4.1 Rete

Le chiamate e i dati passano da un dispositivo all'altro con WebRTC, tramite PeerJS.

PeerJS usa il server di segnalazione pubblico e gratuito `0.peerjs.com`. Non c'è un backend nostro.

Il server serve solo a far trovare i dispositivi tra loro: la voce non passa dal server.

### 4.2 Il dispositivo della classe (hub)

Il dispositivo su cui il docente crea la classe diventa l'**hub**.

L'hub apre un peer PeerJS con un ID fisso: `dnyfi1-<CODICE>-hub`.

Il CODICE è il nome della classe normalizzato da `codiceDa()`: maiuscolo, senza accenti, senza spazi, solo lettere e numeri, da 3 a 24 caratteri.

L'hub:
- conserva lo stato della classe in `localStorage`, nella chiave `dny_hub_<CODICE>`
- accetta le connessioni dati di corsisti e docenti
- ammette i corsisti
- tiene la rubrica, cioè quale peer risponde a ogni interno
- inoltra (relay) i messaggi di controllo tra i dispositivi
- registra manovre, esiti e valutazioni

Tutti gli altri dispositivi sono client: aprono un peer con un ID casuale e una connessione dati verso l'hub.

**Se l'hub è spento, nessuno può collegarsi.** È il limite principale dell'architettura.

### 4.3 Altri docenti

Una classe ha al massimo 3 docenti. Gli altri docenti si collegano all'hub come client remoti, con il messaggio `tlogin`.

Le password non viaggiano e non sono salvate in chiaro: si usa SHA-256 di `CODICE|password`.

### 4.4 Chiamate

Le chiamate audio sono `MediaConnection` di PeerJS, dirette tra i due dispositivi.

I metadati della chiamata sono: `from`, `callId`, `scen`, `transfer`, `annunciato`, `ritorno`, `rext`, `ultimo`, `sup`.

Le manovre di controllo, cioè hangup, hold e unhold, viaggiano come messaggi relay attraverso l'hub.

Chiamare lo 0, il centralino:
- l'hub mantiene la lista degli operatori, al massimo 5, con i liberi per primi
- chi chiama prova gli operatori in ordine
- se nessuno è libero, chi chiama entra in **coda** (`coda-entra`, `coda-pos` e `turno`)

Trasferimenti:
- **trasferimento cieco**: `transfer` più `expect`. Se l'interno non risponde entro 25 secondi, la chiamata torna all'operatore.
- **trasferimento con annuncio**: l'operatore chiama il collega e poi passa la chiamata. Il collega la riceve con risposta automatica.

Conferenza a tre: si fa con mixer WebAudio e `RTCRtpSender.replaceTrack`.

Supervisione del docente, con tre modi: Ascolta, Suggerisci e Intervieni (`sup` e `sup-modo`).

Il corsista mescola il suo microfono e l'audio remoto, e chiama il docente. In Intervieni, la traccia che il corsista invia diventa microfono più docente.

Il codice dell'attesa condivisa, cioè il parcheggio (`parcheggia` e `ritira`), è ancora nell'hub, ma i tasti sono stati tolti su richiesta.

### 4.5 Tenuta nel tempo e ricollegamento

| Meccanismo | Valore |
|---|---|
| Ping dal client all'hub | ogni 10 secondi |
| Il client si ricollega se non riceve risposta | dopo 30 secondi |
| L'hub scarta una connessione silenziosa | dopo 75 secondi |
| Ricollegamento al server PeerJS | ogni 15 secondi, senza limite |
| Timeout di apertura del peer | 20 secondi, poi nuovo tentativo |
| Riapertura dell'hub con l'ID ancora occupato | 24 tentativi ogni 5 secondi, poi modo remoto. Da lì riprova a riprendersi la classe. |
| Wake Lock (schermo acceso) | rinnovato ogni 10 secondi |

Regole importanti, già corrette dopo i problemi del 4 dicembre 2026:
- Quando arriva una nuova connessione dallo stesso peer, quella vecchia viene chiusa. Il suo evento `close` **non** deve togliere la nuova: si controlla `CONNS.get(peer)===e`.
- Una connessione dimenticata dall'hub che manda ancora ping viene chiusa, così il client si ricollega.
- Il client controlla a ogni messaggio `dir` di essere ancora al suo interno (`controllaPosto()`). Se non lo è, rimanda `scegli`.
- Quando lo stesso corsista entra da un secondo dispositivo, il primo riceve `doppio`: va in pausa, ma **non** cancella l'iscrizione.
- `tolto`, che cancella l'iscrizione, si manda solo quando il docente toglie il corsista.

## 5. Ingresso nella classe

Ingresso del docente:
- La prima volta crea la classe, oppure entra con nome della classe, nome e password.
- Viene salvato `dny_doc = {code, nome, pw-hash}`.
- All'avvio `riprendiDocente()` rientra da solo: come hub se sul dispositivo c'è `dny_hub_<code>`, altrimenti come docente remoto.
- La password non viene più chiesta finché non si sceglie "Esci dalla classe".

Ingresso del corsista:
- Scrive il nome della classe e nome e cognome, poi aspetta l'ammissione.
- Riceve un `token`, salvato in `dny_stud = {code, nome, token}`.
- All'avvio rientra da solo.

Il docente può anche aggiungere un corsista a mano (`aggiungi`).

Un corsista già ammesso che rientra senza token, perché ha un dispositivo nuovo o ha cancellato i dati, viene riconosciuto dal nome e ammesso subito.

Uscire dalla classe chiede una doppia conferma (`esciClasse()`).

Il link `?classe=NOME` precompila il nome della classe. Il QR della classe usa proprio questo link.

## 6. Messaggi tra i dispositivi

Tutti i messaggi sono oggetti `{t: tipo, ...}` sulla connessione dati con l'hub.

| Gruppo | Messaggi |
|---|---|
| Ingresso | `join`, `joinres`, `tlogin`, `tloginres`, `tolto`, `doppio` |
| Ruolo e rubrica | `scegli`, `ruolo`, `dir`, `occ` |
| Relay di chiamata | `relay` con dentro `hangup`, `hold`, `unhold`, `transfer`, `expect` |
| Coda | `coda-entra`, `coda-esci`, `coda-pos`, `turno` |
| Messaggi per gli uffici | `msg`, `msg-nuovo`, `msg-tutti`, `msg-letto`, `msg-via` |
| Registro e valutazione | `ev`, `esito`, `solo`, `feed`, `state` |
| Azioni del docente remoto | `tact` con azione: `ammetti`, `ammettiTutti`, `nega`, `riammetti`, `togli`, `aggiungi`, `ufficio`, `docente`, `pw`, `valut`, `cancellaRisultati`, `nomeClasse` |
| Supervisione | `sup`, `sup-modo`, `sup-fine` |
| Tenuta | `ping`, `pong`, `avviso` |

Il ruolo (`scegli` / `ruolo`) può essere:
- `0`: operatore
- `U`: esterno
- `uff`: l'ufficio assegnato dal docente
- `off`: non al telefono dal vivo

## 7. Dati salvati sul dispositivo

Tutti i dati stanno in `localStorage`. Non c'è nessun server di dati.

| Chiave | Contenuto |
|---|---|
| `dny_hub_<CODICE>` | Stato completo della classe, solo sul dispositivo della classe: docenti con hash, corsisti con token, uffici, chiamate, valutazioni, messaggi, feed |
| `dny_doc` | Ingresso del docente su questo dispositivo |
| `dny_stud` | Ingresso del corsista su questo dispositivo |
| `dny_nomi` | Come è stato scritto il nome della classe, per leggerlo bene |
| `dny_ris` | Risultati delle esercitazioni da solo |
| `dny_agenda` | Appunti dell'Agenda |
| `dny_reg` | Registro delle chiamate |
| `dny_imp`, `dny_annunci`, `dny_modo` | Impostazioni: suoni, promemoria, annunci brevi o dettagliati, modalità |
| `dny_nome` | Nome usato nelle esercitazioni da solo |
| `dny_pres` | Vecchio stato di presenza: non più usato, viene cancellato all'avvio |

La classe si può spostare su un altro dispositivo:
- dal dispositivo della classe, "Scarica il file della classe" crea un file JSON con tutto `S`
- dall'altro dispositivo, "Carica il file di una classe" lo carica, dalla pagina Docenti

Se si cancellano i dati di Chrome sul dispositivo della classe, la classe si perde.

## 8. Esercitazioni da solo

L'elenco `SC` contiene 17 scenari. Ogni scenario ha una serie di passi: `man`, `fr`, `dice`, `vuoto`, `nota`, `fine`.

- **Base**: si sceglie la frase giusta tra alcune proposte.
- **Avanzata**: si scrive la frase, e l'app la controlla cercando parole chiave.

La voce usa `speechSynthesis`, in italiano oppure in inglese per la chiamata in inglese.

Se dopo 3 secondi la voce non è partita, l'app passa allo screen reader e avvisa.

Le richieste per chi fa l'esterno dal vivo sono nell'elenco `RICH`, da r1 a r16. Gli uffici sono nell'elenco `UFFICI`.

## 9. Accessibilità

Annunci:
- c'è una coda di annunci in una regione `aria-live`; quelli che arrivano entro 150 ms vengono uniti
- gli annunci possono essere brevi o dettagliati
- ogni manovra ha il suo suono (earcon)
- ogni 20 secondi suona un promemoria se c'è qualcuno in attesa

Controlli:
- i pulsanti a scelta usano `aria-pressed` e non radio button, perché TalkBack non leggeva bene i radio button
- le conferme usano un `<dialog>` accessibile al posto di `confirm()`
- quando arriva una chiamata, il focus va su Presa

Testo e temi:
- la dimensione del testo è `min(DIM%, 7.2vw)`, con DIM da 100 a 300%
- le classi `.grande` ed `.enorme` cambiano la disposizione
- per non spezzare le parole si usa `overflow-wrap:normal; word-break:normal; hyphens:none`
- ci sono 4 temi con soli colori primari: scuro (predefinito), nero e giallo, blu notte, chiaro

Tastiera del computer:

| Tasto | Manovra |
|---|---|
| F2 | Presa |
| F3 | Inoltro |
| F4 | Chiudi |
| Alt+A | Attesa |

L'elenco completo è nel Menu, in Comandi da tastiera.

## 10. Microfono

Il microfono viene chiesto solo per le chiamate dal vivo, mai per le esercitazioni da solo.

Se il microfono non va, l'app dà istruzioni diverse a seconda dell'errore e del sistema: Android, iOS o computer.

Intanto usa uno stream muto, così si sentono comunque gli altri.

"Prova il microfono" misura il livello del suono con un analizzatore audio.

## 11. Limiti noti e miglioramenti consigliati

1. **Server PeerJS pubblico.** È gratuito ma non garantito: può essere lento o fermo. Il miglioramento più importante è installare un server PeerJS nostro, il pacchetto npm `peer` o l'immagine Docker `peerjs/peerjs-server`, e passare `host`, `port`, `path` e `secure` a `new Peer()` dentro `apriPeer()`.
2. **TURN.** Su reti molto chiuse, come scuole o aziende, serve un server TURN per far passare la voce. Va aggiunto in `config.iceServers`.
3. **Hub su un solo dispositivo.** Se si spegne, la lezione si ferma. Un server con lo stato della classe toglierebbe questo limite.
4. **Dati solo locali.** Non c'è un backup automatico: c'è solo il file della classe da scaricare.
5. **Prove con dispositivi veri.** Le prove automatiche usano una finta PeerJS. Il comportamento con reti e microfoni reali va verificato sul campo.

## 12. Prove automatiche

Nella cartella `test/`:
- `mockpeer.js`: una finta PeerJS che passa i messaggi tra pagine Playwright attraverso Python. Simula anche cali di rete (`__mpHalfClose`, `__mpLate`).
- Script Python con Playwright:

| Script | Cosa prova |
|---|---|
| `live15c.py` | Docente più 15 corsisti, 5 chiamate in contemporanea, coda |
| `live2.py` | Tutte le manovre, conferenza, messaggi, supervisione, registro |
| `collega.py` | Classe sul computer e docente collega sul tablet |
| `persist.py` | Persistenza e uscita dalla classe |
| `docente_una_volta.py` | Il docente entra una volta sola, anche dopo il cambio della password |
| `corsista_una_volta.py` | Il corsista entra una volta sola, cadute di rete, due dispositivi |
| `aggiungi.py` | Il docente aggiunge i corsisti |
| `riapri.py` | Riapertura dell'hub con l'ID ancora occupato |
| `ufficio_perso2.py` | Il corsista resta nel suo ufficio dopo i cali di rete |
| `nome.py`, `zero.py` | Nome della classe; l'esterno compone 0 |

Gli script usano percorsi assoluti, come `/home/claude/...`. Vanno adattati alla propria macchina.

Requisiti: Python 3, `pip install playwright` e `playwright install chromium`.

Oltre a questi script, durante lo sviluppo sono state fatte verifiche automatiche su:
- accessibilità: etichette, ruoli, focus
- contrasto in ogni tema e pagina
- parole non spezzate: 3 larghezze per 7 dimensioni di testo, su 22 pagine
- lettura dei codici QR con OpenCV

## 13. Mappa del codice in `index.html`

Le parti si trovano cercando questi nomi.

| Parte | Cosa cercare |
|---|---|
| Stili e temi | `<style>`, `[data-tema=...]` |
| Pagine (sezioni `.schermo`) | `s-home`, `s-telefono`, `s-pannello`, `s-guida`, `s-manovre` |
| Rete | `apriPeer`, `collegaHub`, `avviaHub`, `hubGestisci`, `daHub`, `chiudiRete` |
| Ingresso | `entraCorsista`, `entraDocenteLocale`, `entraDocenteRemoto`, `riprendiDocente`, `esciClasse` |
| Azioni del docente | `function azione` |
| Telefono | `chiama`, `chiamataInArrivo`, `presa`, `attesa`, `inoltro`, `chiudiLinea`, `fineRemota`, `conferenza` |
| Pannello del docente | `disegnaPannello`, `tabCorsisti`, uffici, in tempo reale, valutazioni, supervisione |
| Esercitazioni da solo | `SC`, `SOLO` |
| Annunci e suoni | `annuncia`, `ann`, `suono`, `beep` |
| Codice QR | `qrMatrice`, `qrSvg` |
| Avvio | `(function avvio()` |
