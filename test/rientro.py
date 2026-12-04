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
    await Dn.click('#h-docenti'); await Dn.fill('#d-codice','Prato1'); await Dn.fill('#d-nome','Denisa Muresan'); await Dn.fill('#d-pw','tablet123'); await Dn.click('#f-dentra button[type=submit]'); await W(Dn,1500)
    async def esci(p):
      await p.click('#b-menu'); await W(p,300); await p.click('#mn-esci'); await W(p,300)
      for i in range(2):
        await p.click('dialog[open] button:has-text("Sì")'); await W(p,400)
    await esci(Dn); await esci(T); await W(T,1000)
    print('usciti:',await vis(T),await vis(Dn))
    # Denisa prova a entrare dal tablet mentre il PC è fuori
    await Dn.click('#h-docenti'); await Dn.fill('#d-codice','Prato1'); await Dn.fill('#d-nome','Denisa Muresan'); await Dn.fill('#d-pw','tablet123'); await Dn.click('#f-dentra button[type=submit]'); await W(Dn,9000)
    print('tablet con PC fuori:',await vis(Dn),'|',await Dn.evaluate("[...document.querySelectorAll('[aria-live]')].map(e=>e.textContent).join(' / ')"),'|',await Dn.evaluate("document.querySelector('#d-stato,#t-rete,#h-stato')&&[...document.querySelectorAll('#t-rete,#h-stato,#ci-rete')].map(e=>e.textContent).join(' | ')"))
    # il PC rientra
    await T.click('#h-docenti'); await W(T,300); print('PC form:',await vis(T))
    await T.fill('#d-codice','Prato1'); await T.fill('#d-nome','Marco Bianchi'); await T.fill('#d-pw','password1'); await T.click('#f-dentra button[type=submit]'); await W(T,2000)
    print('PC rientra:',await vis(T)); await W(Dn,12000); print('tablet dopo:',await vis(Dn))
    print('errori:',sum([p._errs for p in [T,Dn]],[]))
    await b.close()
asyncio.run(main())
