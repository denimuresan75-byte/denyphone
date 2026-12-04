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
    await T.click('[data-tab=corsisti]'); await W(T,400)
    await T.fill('#ag-nome','Luca Neri'); await T.click('[data-k=ag-ok]'); await W(T,800)
    print('1 elenco docente:',[l for l in (await T.inner_text('#p-corpo')).split(chr(10)) if 'Luca' in l][:2])
    ac,A=await ctxpage('A'); await A.click('#h-corsisti'); await A.fill('#c-codice','prato1'); await A.fill('#c-nome','luca neri'); await A.click('#f-corsista button[type=submit]'); await W(A,1500)
    print('2 Luca entra subito:',await vis(A))
    # corsista in attesa, poi il docente lo aggiunge a mano
    bc,B=await ctxpage('B'); await B.click('#h-corsisti'); await B.fill('#c-codice','Prato1'); await B.fill('#c-nome','Anna Verdi'); await B.click('#f-corsista button[type=submit]'); await W(B,1200)
    print('3 Anna aspetta:',await vis(B))
    await T.fill('#ag-nome','Anna Verdi'); await T.click('[data-k=ag-ok]'); await W(T,1500)
    print('3 Anna ammessa:',bool(await B.evaluate("JSON.parse(localStorage.getItem('dny_stud')||'{}').token")))
    await A.reload(); await W(A,1500); await A.click('#h-corsisti'); await W(A,800); print('4 Luca riapre:',await vis(A))
    print('errori:',sum([p._errs for p in [T,A,B]],[]))
    await b.close()
asyncio.run(main())
