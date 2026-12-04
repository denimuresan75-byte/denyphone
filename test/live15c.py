import asyncio, json, time
from playwright.async_api import async_playwright
APP='file:///home/claude/denyphone-vivo/index.html'
MOCK=open('/home/claude/test/mockpeer.js').read()
pages={}; ids={}; contatore={'msg':0}
NOMI=['Mario Rossi','Anna Neri','Luca Verdi','Giulia Bianchi','Paolo Gialli','Rita Blu','Sara Conti','Marco Galli','Elena Marini','Davide Greco','Chiara Romano','Simone Costa','Laura Fontana','Andrea Ferri','Francesca Russo']
async def main():
  async with async_playwright() as pw:
    b=await pw.chromium.launch(args=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--autoplay-policy=no-user-gesture-required','--disable-gpu'])
    async def nuova(nome):
      ctx=await b.new_context(permissions=['microphone']); pg=await ctx.new_page(); pages[nome]=pg
      errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg._errs=errs
      async def who(src,id):
        if id in ids and ids[id] is not src['page']: return True
        ids[id]=src['page']; return False
      async def bye(src,id):
        if ids.get(id) is src['page']: ids.pop(id,None)
      async def snd(src,s):
        contatore['msg']+=1
        m=json.loads(s); tgt=ids.get(m['to'])
        if tgt is None:
          if m['t']=='call':
            await asyncio.sleep(.2); await src['page'].evaluate('s=>window.__mpRecv(s)',json.dumps({'t':'unavail','to':m['from'],'target':m['to']}))
          return
        asyncio.ensure_future(tgt.evaluate('s=>window.__mpRecv(s)',s))
      await pg.expose_binding('__mpWho',who); await pg.expose_binding('__mpBye',bye); await pg.expose_binding('__mpSend',snd)
      await pg.add_init_script(MOCK+";window.speechSynthesis&&0;")
      await pg.route('**/peerjs*',lambda r:r.fulfill(body='',content_type='text/javascript'))
      for pat in ['**/fonts.googleapis.com/**','**/qrcode*']: await pg.route(pat,lambda r:r.abort())
      await pg.goto(APP); return pg
    W=lambda p,ms=500: p.wait_for_timeout(ms)
    lin=lambda p: p.inner_text('#t-linee')
    t0=time.time()
    T=await nuova('T')
    await T.click('#h-docenti'); await T.fill('#n-classe','Corso 15'); await T.fill('#n-nome','Denisa Muresan'); await T.fill('#n-pw','password1'); await T.fill('#n-pw2','password1')
    await T.click('#f-dcrea button[type=submit]'); await W(T,800)
    code=await T.evaluate("JSON.parse(localStorage.getItem('dny_doc')).code")
    P=[]
    for nome in NOMI:
      p=await nuova(nome); P.append(p); await p.click('#h-corsisti'); await p.fill('#c-codice',code); await p.fill('#c-nome',nome); await p.click('#f-corsista button[type=submit]')
    await W(T,2500)
    await T.click('[data-tab=corsisti]'); await W(T,300); print('richieste:',(await T.inner_text('#p-corpo')).split('\n')[0])
    await T.click('[data-k=tutti]'); await W(T,2500)
    ammessi=sum([1 for p in P if True]); 
    stati=[await p.evaluate("[...document.querySelectorAll('.schermo')].find(s=>!s.hidden).id") for p in P]
    print('corsisti nella classe:',stati.count('s-corsista-info'),'su',len(P))
    # ruoli: 3 operatori, 5 esterni, 7 uffici
    OPS,EST,UFF=P[0:3],P[3:8],P[8:15]
    exts=['201','202','203','204','205','208','211']
    await T.click('[data-tab=uffici]'); await W(T,500)
    hub=await T.evaluate("JSON.parse(localStorage.getItem('dny_hub_'+JSON.parse(localStorage.getItem('dny_doc')).code)).corsisti")
    cid={c['nome']:c['id'] for c in hub}
    for i,p in enumerate(UFF):
      await T.select_option('#uf-'+cid[NOMI[8+i]],exts[i]); await W(T,250)
    for p in P: await p.click('#ci-comincia'); await p.click('#sc-vivo')
    await W(T,1500)
    for p in OPS: await p.click('#ru-op')
    for p in EST: await p.click('#ru-est')
    await W(T,2000)
    print('pannello operatore:',await OPS[0].inner_text('#blf-sintesi'))
    liberi=[l for l in (await OPS[0].inner_text('#blf-elenco')).split('\n') if l.strip() in ('libero',)]
    print('uffici liberi visti dall\'operatore:',len(liberi))
    # tutti gli esterni chiamano insieme, ognuno con una richiesta diversa
    rich=['r1','r2','r3','r6','r7']
    for i,p in enumerate(EST): await p.select_option('#t-scelta',rich[i])
    await asyncio.gather(*[p.click('#t-chiama-comune') for p in EST]); await W(T,2500)
    st=[(await lin(p)).split('\n')[0] for p in EST]
    print('esterni:',[('coda' if 'coda' in s else 'squilla/chiama' if 'chiamando' in s else s[9:40]) for s in st])
    print('sintesi:',await OPS[0].inner_text('#blf-sintesi'))
    target={'r1':'201','r2':'203','r3':'208','r6':'205','r7':'211'}
    # ciclo: ogni operatore risponde, mette in attesa, inoltra senza annuncio all'ufficio giusto
    async def gestisci(op):
      for giro in range(10):
        await W(op,700)
        l=await lin(op)
        if 'squilla' not in l: continue
        await op.keyboard.press('F2'); await W(op,400)
        scen=await op.evaluate("(denyphoneStato().linee.find(l=>l&&l.stato==='parla')||{}).scen")
        await op.keyboard.press('Alt+KeyA'); await W(op,200)
        await op.fill('#t-numero',target.get(scen,'201')); await op.keyboard.press('F3'); await W(op,1200)
    async def uffici():
      for giro in range(30):
        for p in UFF:
          if 'squilla' in await lin(p): await p.keyboard.press('F2')
        await W(T,500)
    await asyncio.gather(*[gestisci(o) for o in OPS],uffici())
    await W(T,2000)
    st=[(await lin(p)).split('\n')[0] for p in EST]
    print('annunci est:',[await p.evaluate("[...document.querySelectorAll('[aria-live]')].map(e=>e.textContent).join(' / ')") for p in EST]);print('ops:',[await o.evaluate("JSON.stringify(denyphoneStato())") for o in OPS]);print('annunci op:',[await o.evaluate("[...document.querySelectorAll('[aria-live]')].map(e=>e.textContent).join(' / ')") for o in OPS]);print('x',await EST[4].evaluate("[...document.querySelectorAll('[aria-live]')].map(e=>e.textContent).join(' / ')"))
    print('esterni dopo:',[s[9:60] for s in st])
    print('coda finale:',await OPS[0].inner_text('#blf-sintesi'))
    await T.click('[data-tab=vivo]'); await W(T,800)
    txt=await T.inner_text('#p-corpo')
    print('esiti corretti:',txt.count('Esito: corretta'),'con errori:',txt.count('Esito: con errori'),'in corso:',txt.count('Esito: in corso'))
    await T.click('[data-tab=sup]'); await W(T,500); sup=await T.inner_text('#p-corpo'); print('supervisione, persone al telefono:',sup.count('Telefono:'))
    print('messaggi scambiati in rete:',contatore['msg'],'tempo:',round(time.time()-t0),'s')
    tot=0
    for n,p in pages.items():
      if p._errs: tot+=1; print(n,'ERR',p._errs[:2])
    print('pagine con errori:',tot)
    await b.close()
asyncio.run(main())
