from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge')
 p=b.new_page(viewport=dict(width=1440,height=960),device_scale_factor=1)
 p.on('pageerror',lambda e:print(e))
 p.set_default_timeout(3500)
 p.goto('http://localhost:5173')
 def shot(n):
  p.wait_for_timeout(350)
  p.screenshot(path='docs/'+n+'.png',full_page=True)
  print(n,p.evaluate('document.documentElement.scrollWidth'))
 def click(s):p.get_by_role('button',name=s).first.click()
 p.locator('.stats').wait_for()
 shot('dash')
 click('Simulations')
 click('Comparer')
 p.locator('.proof').wait_for()
 click('Arbre de Kruskal')
 shot('arbre')
 click('Plan sous budget')
 shot('sim')
 click('Analyse comparative')
 shot('analytics')
 click('Rapports')
 shot('reports')
 click('Conception')
 shot('edit')
 for width in [390,980,1180]:
  p.set_viewport_size(dict(width=width,height=900))
  for title in ['Tableau de bord','Simulations','Analyse comparative','Rapports','Conception','Inspection']:
   click(title)
   p.wait_for_timeout(180)
   assert p.evaluate('document.documentElement.scrollWidth')<=width,title
