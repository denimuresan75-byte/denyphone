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
    async def diag(p,nome):
      await p.click('#b-menu'); await W(p,300); await p.click('[data-vai=s-diagnosi]'); await W(p,300); await p.click('#dg-via'); await W(p,14000)
      print(nome,':',(await p.inner_text('#dg-lista')).replace(chr(10),' || '))
    await diag(T,'CLASSE'); await diag(A,'CORSISTA')
    ids.pop('dnyfi1-PRATO1-hub',None); await T.goto('about:blank'); await W(A,500); await diag(A,'CORSISTA, CLASSE CHIUSA')
    print('errori:',A._errs)
    await b.close()
asyncio.run(main())
