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
    S=[]
    for nome in ['Mario Rossi','Anna Verdi']:
      c,p=await ctxpage(nome); S.append(p); await p.click('#h-corsisti'); await p.fill('#c-codice','Prato1'); await p.fill('#c-nome',nome); await p.click('#f-corsista button[type=submit]'); await W(p,600)
    await T.click('[data-tab=corsisti]'); await W(T,500); await T.click('[data-k=tutti]'); await W(T,1200)
    await T.click('[data-tab=uffici]'); await W(T,500)
    sel=T.locator('#p-corpo select').first; await sel.select_option(value='201'); await W(T,1000)
    for p in S: await p.click('#ci-comincia'); await p.click('#sc-vivo')
    await W(T,1200); await S[0].click('#ru-uff'); await S[1].click('#ru-est'); await W(T,1500)
    async def stato201(): return await S[1].evaluate("[...document.querySelectorAll('#t-blf *')].map(e=>e.textContent).find(t=>/^\\s*201/.test(t))||document.querySelector('#t-blf').innerText.split('\\n').filter(t=>t.includes('201')).join(' ')")
    print('prima:',await S[1].inner_text('#t-blf'))
    async def prova(attesa):
      # il dispositivo della classe si riapre mentre il server tiene ancora occupato il suo nome
      gc,G=await ctxpage('G'); hid='dnyfi1-PRATO1-hub'
      ids[hid]=G; await T.reload()
      await T.click('#h-docenti') if await T.locator('#h-docenti').is_visible() else None
      await W(T,attesa*1000)
      print(' durante:',await T.inner_text('#t-rete') if await T.locator('#t-rete').count() else '', '|',await T.evaluate("document.querySelector('#h-stato').textContent"))
      ids.pop(hid,None); await W(T,25000)
      print(' dopo che si libera:',await T.evaluate("document.querySelector('#h-stato').textContent"),'| ruoli corsisti:',[await p.evaluate("denyphoneStato().ruolo") for p in S])
      await gc.close()
    print('A: nome occupato per 15 secondi'); await prova(15)
    print('B: nome occupato per 150 secondi'); await prova(150)
    await S[1].fill('#t-numero','201'); await S[1].keyboard.press('F2'); await W(T,1500)
    print('chiamata al 201:',await S[0].evaluate("JSON.stringify(denyphoneStato())"))
    print('errori:',sum([p._errs for p in [T]+S],[]))
    await b.close()
asyncio.run(main())
