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
    await T.click('#h-docenti'); await T.fill('#n-classe','Prato'); await T.fill('#n-nome','Denisa Muresan'); await T.fill('#n-pw','password1'); await T.fill('#n-pw2','password1'); await T.click('#f-dcrea button[type=submit]'); await W(T,800)
    code=await T.evaluate("JSON.parse(localStorage.getItem('dny_doc')).code")
    ac,A=await ctxpage('A')
    await A.click('#h-corsisti'); await A.fill('#c-codice',code); await A.fill('#c-nome','Mario Rossi'); await A.click('#f-corsista button[type=submit]'); await W(A,1200)
    print('A in attesa:',await vis(A))
    # A chiude l'app prima dell'ammissione e la riapre
    await A.reload(); await W(A,1500); await A.click('#h-corsisti'); print('A riaperta, in attesa:',await vis(A),'|',await A.inner_text('#at-testo'))
    await T.click('[data-tab=corsisti]'); await W(T,400); await T.click('[data-k=tutti]'); await W(T,1200)
    print('A ammessa:',await vis(A))
    # A chiude l'app (tasto) e la riapre: niente dati da rimettere
    await A.click('#b-chiudi-app'); await A.click('#dlg-si'); await W(A,600); print('A chiusa:',await A.inner_text('#ch-testo'))
    await A.reload(); await W(A,1500); print('A home:',await A.inner_text('#h-stato')); await A.click('#h-corsisti'); print('A corsisti ->',await vis(A))
    # docente chiude e riapre
    await T.reload(); await W(T,1500); print('T home:',await T.inner_text('#h-stato')); await T.click('#h-docenti'); print('T docenti ->',await vis(T))
    await A.wait_for_timeout(8000); print('A ricollegata:',await A.inner_text('#h-stato') if await vis(A)=='s-home' else await A.inner_text('#ci-rete'))
    # menu: esci dalla classe con doppia conferma
    await A.click('#b-menu'); print('menu A:',await A.inner_text('#mn-classe'), 'tasto visibile:',await A.is_visible('#mn-esci'))
    await A.click('#mn-esci'); print('1a domanda:',await A.inner_text('#dlg-t')); await A.click('#dlg-no'); await W(A,300); print('dopo No:',await vis(A), 'ancora dentro:',await A.evaluate("!!localStorage.getItem('dny_stud')"))
    await A.click('#mn-esci'); await A.click('#dlg-si'); await W(A,300); print('2a domanda:',await A.inner_text('#dlg-t')); await A.click('#dlg-si'); await W(A,500)
    print('uscita:',await vis(A),'dati cancellati:',await A.evaluate("!localStorage.getItem('dny_stud')"))
    await A.reload(); await W(A,800); await A.click('#h-corsisti'); print('dopo uscita chiede i dati:',await vis(A))
    for p in (T,A):
      if p._errs: print('ERR',p._errs)
    await b.close()
asyncio.run(main())
