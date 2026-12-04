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
    await T.click('#h-docenti'); await T.fill('#n-classe','Prato Uno'); await T.fill('#n-nome','Denisa Muresan'); await T.fill('#n-pw','password1'); await T.fill('#n-pw2','password1'); await T.click('#f-dcrea button[type=submit]'); await W(T,1000)
    code=await T.evaluate("JSON.parse(localStorage.getItem('dny_doc')).code"); print('codice:',code,'| schermo docente:',await vis(T), '| hub:',await T.evaluate("!!document.querySelector('#p-info')&&document.querySelector('#p-info').textContent"))
    await T.click('[data-tab=classe]'); await W(T,300); print('tab classe:',(await T.inner_text('#p-corpo'))[:400].replace(chr(10),' | '))
    # secondo docente sceglie lo stesso nome
    uc,U=await ctxpage('U')
    await U.click('#h-docenti'); await U.fill('#n-classe','prato uno'); await U.fill('#n-nome','Altro Docente'); await U.fill('#n-pw','password2'); await U.fill('#n-pw2','password2'); await U.click('#f-dcrea button[type=submit]'); await W(U,800)
    print('doppione: schermo',await vis(U),'| salvata?',await U.evaluate("localStorage.getItem('dny_doc')"),'| annuncio:',await U.evaluate("[...document.querySelectorAll('[aria-live]')].map(e=>e.textContent).join(' ')"))
    # corsista scrive il nome in modo libero
    ac,A=await ctxpage('A')
    await A.click('#h-corsisti'); await A.fill('#c-codice','  prato  uno '); await A.fill('#c-nome','Mario Rossi'); await A.click('#f-corsista button[type=submit]'); await W(A,1200)
    print('A in attesa:',await vis(A))
    await T.click('[data-tab=corsisti]'); await W(T,400); print('tab corsisti:',(await T.inner_text('#p-corpo'))[:300].replace(chr(10),' | ')); print('rete T:',await T.evaluate('document.body.innerText.match(/Classe aperta[^\\n]*|Non riesco[^\\n]*/)')); await T.click('#p-corpo button:text-is("Ammetti"), [data-k=tutti] >> nth=0'); await W(T,1200)
    print('A ammessa:',await vis(A)); await A.click('#b-menu'); print('menu A:',await A.inner_text('#mn-classe'))
    # nome troppo corto
    vc,V=await ctxpage('V'); await V.click('#h-docenti'); await V.fill('#n-classe','A1'); await V.fill('#n-nome','X Y'); await V.fill('#n-pw','password3'); await V.fill('#n-pw2','password3'); await V.click('#f-dcrea button[type=submit]'); await W(V,500)
    print('corto salvato?',await V.evaluate("localStorage.getItem('dny_doc')"))
    print('errori:',T._errs+U._errs+A._errs+V._errs)
    await b.close()
asyncio.run(main())
