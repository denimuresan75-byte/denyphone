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
    dc,Dn=await ctxpage('D')
    await Dn.click('#h-docenti'); await Dn.fill('#d-codice','prato 1'); await Dn.fill('#d-nome','denisa muresan'); await Dn.fill('#d-pw','tablet123'); await Dn.click('#f-dentra button[type=submit]'); await W(Dn,1500)
    print('1 Denisa entra:',await vis(Dn))
    # 2 Denisa chiude e riapre, tocca subito Docenti
    await Dn.reload(); await Dn.click('#h-docenti'); print('2 subito dopo Docenti:',await vis(Dn)); await W(Dn,2500); print('2 dopo poco:',await vis(Dn))
    # 3 Denisa apre il link con la classe
    await Dn.goto(Dn.url.split('?')[0]+'?classe=Prato1'); await W(Dn,2000); await Dn.click('#h-docenti') if await Dn.locator('#h-docenti').is_visible() else None; await W(Dn,1500); print('3 dal link:',await vis(Dn))
    # 4 il dispositivo della classe si riapre con il nome ancora occupato, il docente tocca subito Docenti
    gc,G=await ctxpage('G'); hid='dnyfi1-PRATO1-hub'; ids[hid]=G; await T.reload(); await W(T,500)
    await T.click('#h-docenti'); print('4 mentre riapre:',await vis(T))
    await W(T,8000); ids.pop(hid,None); await W(T,9000); print('4 dopo:',await vis(T))
    # 5 il docente cambia la sua password e riapre
    await T.click('[data-tab=classe]'); await W(T,300); await T.fill('#pw-v','password1'); await T.fill('#pw-n','nuovapass9'); await T.click('[data-k=pw-ok]'); await W(T,800)
    await T.reload(); await W(T,2000); await T.click('#h-docenti'); await W(T,1500); print('5 dopo cambio password:',await vis(T))
    # 6 Denisa cambia la sua password e riapre
    await Dn.click('[data-tab=classe]'); await W(Dn,300); await Dn.fill('#pw-v','tablet123'); await Dn.fill('#pw-n','tablet456'); await Dn.click('[data-k=pw-ok]'); await W(Dn,1200)
    await Dn.reload(); await W(Dn,2500); await Dn.click('#h-docenti'); await W(Dn,1500); print('6 Denisa dopo cambio password:',await vis(Dn))
    print('errori:',sum([p._errs for p in [T,Dn]],[]))
    await b.close()
asyncio.run(main())
