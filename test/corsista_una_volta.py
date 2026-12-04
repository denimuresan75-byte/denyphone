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
    ac,A=await ctxpage('A'); await A.click('#h-corsisti'); await A.fill('#c-codice','Prato1'); await A.fill('#c-nome','Mario Rossi'); await A.click('#f-corsista button[type=submit]'); await W(A,800)
    await A.reload(); await W(A,1500); print('1 riaperta in attesa:',await A.evaluate("localStorage.getItem('dny_stud')"))
    await T.click('[data-tab=corsisti]'); await W(T,500); await T.click('[data-k=tutti]'); await W(T,1500)
    print('1 ammessa:',await vis(A))
    for i in range(3):
      await A.reload(); await W(A,1500); await A.click('#h-corsisti'); await W(A,800)
    print('2 dopo 3 riaperture:',await vis(A),'|',await A.inner_text('#h-stato') if await A.locator('#h-stato').is_visible() else '')
    # collegamento vecchio ancora vivo mentre il telefono si ricollega
    await A.evaluate('__mpHalfClose()'); await W(A,6000); await A.evaluate('__mpLate()'); await W(A,2000)
    await A.reload(); await W(A,2000); await A.click('#h-corsisti'); await W(A,800)
    print('3 dopo cadute di rete:',await vis(A),'| registrazione:',bool(await A.evaluate("JSON.parse(localStorage.getItem('dny_stud')||'{}').token")))
    # stesso corsista su un secondo dispositivo
    bc,B2=await ctxpage('B2'); await B2.click('#h-corsisti'); await B2.fill('#c-codice','Prato1'); await B2.fill('#c-nome','mario rossi'); await B2.click('#f-corsista button[type=submit]'); await W(B2,1500)
    print('4 secondo dispositivo entra senza attesa:',await vis(B2))
    print('4 primo dispositivo resta iscritto:',bool(await A.evaluate("JSON.parse(localStorage.getItem('dny_stud')||'{}').token")),'|',await vis(A))
    await A.click('#h-corsisti'); await W(A,1500); print('4 primo riprende:',await vis(A))
    print('errori:',sum([p._errs for p in [T,A,B2]],[]))
    await b.close()
asyncio.run(main())
