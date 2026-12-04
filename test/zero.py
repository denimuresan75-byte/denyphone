import asyncio, json
from playwright.async_api import async_playwright
APP='file:///home/claude/denyphone-vivo/index.html'
MOCK=open('/home/claude/test/mockpeer.js').read()
ids={}
async def main():
  async with async_playwright() as pw:
    b=await pw.chromium.launch()
    async def ctxpage(nome):
      ctx=await b.new_context(); pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg._errs=errs
      async def who(src,id):
        if id in ids and ids[id] is not src['page']: return True
        ids[id]=src['page']; return False
      async def bye(src,id):
        if ids.get(id) is src['page']: ids.pop(id,None)
      async def snd(src,s):
        m=json.loads(s); tgt=ids.get(m['to'])
        if tgt: asyncio.ensure_future(tgt.evaluate('s=>window.__mpRecv(s)',s))
      await ctx.expose_binding('__mpWho',who); await ctx.expose_binding('__mpBye',bye); await ctx.expose_binding('__mpSend',snd)
      await ctx.add_init_script(MOCK)
      await ctx.route('**/peerjs*',lambda r:r.fulfill(body='',content_type='text/javascript'))
      for pat in ['**/fonts.googleapis.com/**','**/qrcode*']: await ctx.route(pat,lambda r:r.abort())
      await pg.goto(APP); return ctx,pg
    vis=lambda p: p.evaluate("[...document.querySelectorAll('.schermo')].find(s=>!s.hidden).id")
    W=lambda p,ms=600: p.wait_for_timeout(ms)
    tc,T=await ctxpage('T')
    await T.click('#h-docenti'); await T.fill('#n-classe','Prato1'); await T.fill('#n-nome','Marco Bianchi'); await T.fill('#n-pw','password1'); await T.fill('#n-pw2','password1'); await T.click('#f-dcrea button[type=submit]'); await W(T,1000)
    await T.click('[data-tab=classe]'); await W(T,300)
    await T.fill('#dc-n','Denisa Muresan'); await T.fill('#dc-p','tablet123'); await T.fill('#dc-p2','tablet123'); await T.click('[data-k=dc-ok]'); await W(T,500)
    print('docenti PC:',await T.evaluate("JSON.parse(localStorage.getItem('dny_hub_PRATO1')).docenti.map(d=>d.nome)"))
    dc,Dn=await ctxpage('D')
    await Dn.click('#h-docenti'); await Dn.fill('#d-codice','prato 1'); await Dn.fill('#d-nome','denisa muresan'); await Dn.fill('#d-pw','tablet123'); await Dn.click('#f-dentra button[type=submit]'); await W(Dn,1500)
    print('Denisa tablet:',await vis(Dn),'|',await Dn.inner_text('#p-info'))
    # password sbagliata
    xc,X=await ctxpage('X'); await X.click('#h-docenti'); await X.fill('#d-codice','Prato1'); await X.fill('#d-nome','Denisa Muresan'); await X.fill('#d-pw','sbagliata1'); await X.click('#f-dentra button[type=submit]'); await W(X,1500)
    print('pw sbagliata:',await vis(X),'|',await X.evaluate("[...document.querySelectorAll('[aria-live]')].map(e=>e.textContent).join(' / ')"))
    # corsisti entrano, Denisa ammette dal tablet
    S=[]
    for nome in ['Mario Rossi','Anna Verdi','Luca Neri']:
      c,p=await ctxpage(nome); S.append(p); await p.click('#h-corsisti'); await p.fill('#c-codice','Prato1'); await p.fill('#c-nome',nome); await p.click('#f-corsista button[type=submit]'); await W(p,600)
    await W(Dn,800); await Dn.click('[data-tab=corsisti]'); await W(Dn,500); await Dn.click('[data-k=tutti]'); await W(Dn,1500)
    print('corsisti ammessi:',[await vis(p) for p in S])
    print('visti dal PC:',await T.evaluate("JSON.parse(localStorage.getItem('dny_hub_PRATO1')).corsisti.map(c=>c.nome+':'+c.stato)"))
    # Denisa chiude e riapre il tablet: resta docente
    await Dn.reload(); await W(Dn,1500); await Dn.click('#h-docenti'); await W(Dn,1500); print('Denisa riapre:',await vis(Dn))
    # telefonata: operatore e esterno
    for p in S: await p.click('#ci-comincia'); await p.click('#sc-vivo')
    await W(T,1200); await S[0].click('#ru-op'); await S[1].click('#ru-est'); await W(T,1500)
    await S[1].click('#tasti button:text-is("0")') if await S[1].locator('#tasti button:text-is("0")').count() else await S[1].fill('#t-numero','0'); print('display esterno:',await S[1].input_value('#t-numero')); await S[1].keyboard.press('F2'); await W(T,1500)
    print('operatore:',(await S[0].inner_text('#t-linee')).split(chr(10))[0] if await S[0].locator('#t-linee').count() else '?')
    await S[0].keyboard.press('F2'); await W(T,800)
    print('dopo presa est:',(await S[1].evaluate("JSON.stringify(denyphoneStato())")))
    print('dopo presa op:',(await S[0].evaluate("JSON.stringify(denyphoneStato())")))
    await T.click('[data-tab=vivo]'); await W(T,800); print('PC tempo reale:',(await T.inner_text('#p-corpo'))[:250].replace(chr(10),' | '))
    await Dn.click('[data-tab=vivo]'); await W(Dn,800); print('tablet tempo reale:',(await Dn.inner_text('#p-corpo'))[:250].replace(chr(10),' | '))
    print('errori:',sum([p._errs for p in [T,Dn,X]+S],[]))
    await b.close()
asyncio.run(main())
