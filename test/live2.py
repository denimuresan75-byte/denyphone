import asyncio, json
from playwright.async_api import async_playwright
APP='file:///home/claude/denyphone-vivo/index.html'
MOCK=open('/home/claude/test/mockpeer.js').read()
pages={}; ids={}
async def main():
  async with async_playwright() as pw:
    b=await pw.chromium.launch(args=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--autoplay-policy=no-user-gesture-required'])
    async def nuova(nome):
      ctx=await b.new_context(permissions=['microphone']); pg=await ctx.new_page(); pages[nome]=pg
      errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg._errs=errs
      async def who(src,id):
        if id in ids and ids[id] is not src['page']: return True
        ids[id]=src['page']; return False
      async def bye(src,id):
        if ids.get(id) is src['page']: ids.pop(id,None)
      async def snd(src,s):
        m=json.loads(s); tgt=ids.get(m['to'])
        if tgt is None:
          if m['t']=='call':
            await asyncio.sleep(.2); await src['page'].evaluate('s=>window.__mpRecv(s)',json.dumps({'t':'unavail','to':m['from'],'target':m['to']}))
          return
        asyncio.ensure_future(tgt.evaluate('s=>window.__mpRecv(s)',s))
      await pg.expose_binding('__mpWho',who); await pg.expose_binding('__mpBye',bye); await pg.expose_binding('__mpSend',snd)
      await pg.add_init_script(MOCK)
      for pat in ['**/peerjs*']: await pg.route(pat,lambda r:r.fulfill(body='',content_type='text/javascript'))
      for pat in ['**/fonts.googleapis.com/**','**/qrcode*']: await pg.route(pat,lambda r:r.abort())
      await pg.goto(APP); return pg
    W=lambda p,ms=500: p.wait_for_timeout(ms)
    lin=lambda p: p.inner_text('#t-linee')
    T=await nuova('T')
    await T.click('#h-docenti'); await T.fill('#n-classe','Prova'); await T.fill('#n-nome','Denisa Muresan'); await T.fill('#n-pw','password1'); await T.fill('#n-pw2','password1')
    await T.click('#f-dcrea button[type=submit]'); await W(T,800)
    code=await T.evaluate("JSON.parse(localStorage.getItem('dny_doc')).code")
    nomi=[('A','Mario Rossi'),('D','Anna Neri'),('B','Giulia Bianchi'),('C','Luca Verdi'),('E','Paolo Gialli'),('F','Rita Blu')]
    for n,nome in nomi:
      p=await nuova(n); await p.click('#h-corsisti'); await p.fill('#c-codice',code); await p.fill('#c-nome',nome); await p.click('#f-corsista button[type=submit]')
    await W(T,1200); await T.click('[data-tab=corsisti]'); await T.click('[data-k=tutti]'); await W(T,800)
    await T.click('[data-tab=uffici]'); await W(T,300)
    cid=await T.evaluate("JSON.parse(localStorage.getItem('dny_hub_'+JSON.parse(localStorage.getItem('dny_doc')).code)).corsisti.find(c=>c.nome=='Giulia Bianchi').id")
    await T.select_option('#uf-'+cid,'204'); await W(T,500)
    P={n:pages[n] for n,_ in nomi}
    for n,p in P.items(): await p.click('#ci-comincia'); await p.click('#sc-vivo')
    await W(T,900)
    await P['A'].click('#ru-op'); await P['D'].click('#ru-op')
    for n in 'CEF': await P[n].click('#ru-est')
    await W(T,900)
    print('BLF A:', (await P['A'].inner_text('#blf-sintesi')), '|', (await P['A'].inner_text('#blf-elenco')).replace('\n',' ')[:160])
    # 1. presenza: B non disturbare, A chiama 204
    await P['B'].click('#pr-dnd'); await W(T,600)
    await P['A'].fill('#t-numero','204'); await P['A'].keyboard.press('F2'); await W(T,900)
    print('1 DND ->', await P['A'].inner_text('#ann-a'), '| BLF 204:', [l for l in (await P['A'].inner_text('#blf-elenco')).split('\n') if 'Servizi' in l or 'non disturbare' in l][:2])
    await P['B'].click('#pr-disp'); await W(T,400)
    # 2. coda: C ed E occupano A e D, F va in coda
    await P['C'].click('#t-chiama-comune'); await W(T,900)
    for n in 'AD':
      if 'squilla' in await lin(P[n]): await P[n].keyboard.press('F2')
    await W(T,500)
    await P['E'].click('#t-chiama-comune'); await W(T,900)
    for n in 'AD':
      if 'squilla' in await lin(P[n]): await P[n].keyboard.press('F2')
    await W(T,700)
    print('2 A:',(await lin(P['A'])).split('\n')[0],'| D:',(await lin(P['D'])).split('\n')[0])
    await P['F'].click('#t-chiama-comune'); await W(T,1200)
    print('2 F coda ->',(await lin(P['F'])).split('\n')[0],'| A sintesi:',await P['A'].inner_text('#blf-sintesi'))
    # chi ha C?
    opC = P['A'] if 'esterno' in (await lin(P['A'])) else P['D']
    # 3. parcheggio: l'operatore con E (o C) parcheggia, l'altro riprende... prima libera l'operatore per F: chiude E
    await opC.keyboard.press('F4'); await W(T,2500)
    print('3 dopo chiusura, F:',(await lin(P['F'])).split('\n')[0],'| op:',(await lin(opC)).split('\n')[0])
    if 'squilla' in await lin(opC): await opC.keyboard.press('F2'); await W(T,500)
    print('3 F in linea:',(await lin(P['F'])).split('\n')[0])
    altro = P['D'] if opC is P['A'] else P['A']
    print('4 tasti attesa condivisa presenti:',await opC.locator('#m-parcheggia, #m-riprendi').count())
    # 5. conferenza: op mette F in attesa, chiama 204, conferenza
    await opC.keyboard.press('Alt+KeyA'); await opC.fill('#t-numero','204'); await opC.keyboard.press('F2'); await W(T,800)
    await P['B'].keyboard.press('F2'); await W(T,600)
    await opC.click('#m-conferenza'); await W(T,500)
    print('5 conferenza:',(await lin(opC)).replace('\n',' | '))
    await opC.keyboard.press('F4'); await W(T,500); print('5 dopo chiudi:',(await lin(opC)).replace('\n',' | '))
    # 6. messaggio per 204
    await opC.click('#m-messaggio'); await opC.fill('#pm-nome','Rita Blu'); await opC.fill('#pm-tel','333 1112222'); await opC.fill('#pm-motivo','Richiamare per pratica'); await opC.select_option('#pm-per','204'); await opC.click('#pm-invia'); await W(T,800)
    print('6 B messaggi:',await P['B'].inner_text('#t-msg'))
    await P['B'].click('#t-msg'); print('6 lista:',(await P['B'].inner_text('#ms-elenco'))[:120].replace('\n',' | ')); await P['B'].click('#b-indietro')
    # 7. supervisione: T ascolta opC
    await T.click('[data-tab=sup]'); await W(T,500)
    print('7 tab:',(await T.inner_text('#p-corpo'))[:300].replace('\n',' | '))
    nomeOp='Mario Rossi' if opC is P['A'] else 'Anna Neri'
    await T.click(f'text=Ascolta {nomeOp}'); await W(T,1500)
    print('7 op annuncio:',await opC.inner_text('#ann-a'),'| T SUP call:',await T.evaluate('typeof SUP'), (await T.inner_text('#p-corpo'))[:200].replace('\n',' | '))
    await T.click(f'text=Suggerisci a {nomeOp}'); await W(T,900); print('7 suggerisci ->',await opC.inner_text('#ann-a'))
    await T.click(f'text=Intervieni con {nomeOp}'); await W(T,900); print('7 intervieni ->',await opC.inner_text('#ann-a'))
    await T.click('text=Smetti'); await W(T,900); print('7 smetti ->',await opC.inner_text('#ann-a') , await opC.inner_text('#ann-p'))
    # registro
    await opC.click('#t-registro'); print('8 registro:',(await opC.inner_text('#reg-elenco'))[:200].replace('\n',' | ')); await opC.click('#b-indietro')
    for n,p in pages.items():
      if p._errs: print(n,'ERR',p._errs)
    await b.close()
asyncio.run(main())
