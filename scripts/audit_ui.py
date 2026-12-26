from playwright.sync_api import sync_playwright
from pypdf import PdfReader
import json,uuid,subprocess,sys
sys.stdout.reconfigure(encoding="utf-8")
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge')
 p=b.new_page(viewport=dict(width=1366,height=900))
 p.set_default_timeout(4500)
 p.on('dialog',lambda d:d.accept())
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto('http://localhost:5173')
 L=p.locator
 def click(t):p.get_by_role('button',name=t).first.click()
 def save(t):
  with p.expect_download() as dl:click(t)
  return dl.value.path()
 L('.stats').wait_for()
 click('Carte')
 L('.leaflet-marker-icon').first.wait_for()
 def zoom():
  return max(L('.leaflet-tile').evaluate_all("tiles=>tiles.map(t=>+t.src.split('/').at(-3))"))
 z=zoom()+1
 L('.leaflet-control-zoom-in').click()
 p.wait_for_function("z=>[...document.querySelectorAll('.leaflet-tile')].some(t=>+t.src.split('/').at(-3)===z)",arg=z)
 L('.project').fill('Audit '+uuid.uuid4().hex[:6])
 assert z==zoom()
 click('Grille hors ligne')
 click('Monde')
 click('Schéma')
 click('Conception')
 click('Inspection')
 for t in ['Latence','Capacité','Coût']:click(t)
 L('button.sort').first.click()
 L('button.row').first.click()
 click('Conception')
 for fmt in ['JSON','CSV']:
  f=save(fmt)
  print(fmt,f.stat().st_size)
  L('[type=file]').set_input_files(dict(name='test.'+fmt.lower(),mimeType='text/plain',buffer=f.read_bytes()))
  p.wait_for_timeout(350)
  assert L('.project').input_value().startswith('Audit')
 click('Simulations')
 def compare():
  click('Comparer')
  L('.impact').first.wait_for()
  print(L('.impact').inner_text())
 compare()
 assert '0 → 100' in L('.impact').inner_text()
 click('Arbre de Kruskal')
 assert L('.measures strong').all_inner_texts()==['5 / 5','0 / 4']
 assert L('.netCanvas line[stroke-width="2.6"]').count()==4
 click('Voir les étapes')
 assert L('.steps').inner_text().count('Coupure du réseau')==4
 click('Plan sous budget')
 assert L('.steps').inner_text().count('Chemin de secours')==4
 assert L('.measures strong').all_inner_texts()==['5 / 5','4 / 4']
 assert L('.netCanvas line[stroke-dasharray]').count()==1
 click('Analyse comparative')
 assert L('.result').count()==5
 click('Rapports')
 assert 'Kruskal' in PdfReader(save('Rapport PDF')).pages[0].extract_text()
 click('Simulations')
 click('Valider le plan')
 p.get_by_label('Liaison modifiée').select_option(label='C ↔ D')
 compare()
 p.get_by_label('Algorithme').select_option('flow')
 compare()
 pdf=PdfReader(save('Rapport PDF')).pages[0].extract_text()
 assert 'Ford-Fulkerson' in pdf and L('.project').input_value() in pdf
 for w in [390,1366]:
  p.set_viewport_size(dict(width=w,height=850))
  p.wait_for_timeout(600)
  assert p.evaluate('document.documentElement.scrollWidth')<=w
 print(errors)
 click('Analyse comparative')
 click('Temps médian')
 L('.js-plotly-plot').get_by_text('µs',exact=True).first.wait_for()
 click('Résultat')
 click('Simulations')
 name=L('.project').input_value()
 def create(path,button):
  with p.expect_response(lambda r:r.url.endswith('/'+path) and r.request.method=='POST') as res:
   p.get_by_role('button',name=button,exact=True).click()
  return res.value.json()['id']
 pid=create('projects','Enregistrer')
 sid=create('scenarios','Enregistrer le scénario')
 assert name.startswith('Audit ') and name[6:].isalnum()
 for token in [pid,sid]:assert token.replace('-','').isalnum()
 def count():
  sql=f"SELECT (SELECT count(*) FROM smartnetwork_projects WHERE id='{pid}' AND name='{name}')+(SELECT count(*) FROM smartnetwork_scenarios WHERE id='{sid}' AND payload::json->'network'->>'name'='{name}')"
  return int(subprocess.check_output(['docker','compose','exec','-T','postgres','psql','-U','smartnetwork','-Atc',sql]))
 assert count()==2
 p.reload()
 p.get_by_label('Projets').select_option(pid)
 p.wait_for_function("n=>document.querySelector('.project').value===n",arg=name)
 click('Simulations')
 L('select[aria-label="Scénarios enregistrés"]').select_option(sid)
 click('Rejouer')
 L('.impact').get_by_text('8 → 12 Mbit/s').wait_for()
 L('.saved button').last.click()
 L('.saved button').last.wait_for(state='detached')
 p.get_by_label('Projets').select_option(pid)
 L('.actions button').get_by_text('Supprimer').click()
 L('.actions button').get_by_text('Supprimer').wait_for(state='detached')
 assert count()==0
 print('PostgreSQL OK')
 click('Nouveau')
 for code in 'XY':
  L('[name=id]').fill(code)
  L('[name=name]').fill('Site '+code)
  click('Ajouter le site')
 L('[name=a]').select_option('X')
 L('[name=b]').select_option('Y')
 for k in ['cost','cap','delay']:L('[name='+k+']').fill('10')
 click('Ajouter la liaison')
 assert len(json.loads(save('JSON').read_bytes())['links'])==1
 assert not errors,errors
 print('Edition OK')
 svg=L('.box > svg').first
 svg.scroll_into_view_if_needed()
 box=svg.bounding_box()
 p.mouse.click(box['x']+box['width']/2,box['y']+box['height']/2)
 L('[name=delay]').fill('7')
 click('Modifier la liaison')
 assert json.loads(save('JSON').read_bytes())['links'][0]['latency_ms']==7
 for file in ['marrakech','serie','demo']:
  with p.expect_response('**/api/v1/networks/validate'):
   L('[type=file]').set_input_files('data/'+file+'.json')
  p.wait_for_timeout(200)
  if file=='marrakech':
   click('Carte')
   assert L('.leaflet-marker-icon').count()==6
   click('Schéma')
   continue
  click('Simulations')
  p.get_by_label('Algorithme').select_option('flow')
  compare()
  assert ('5 → 9' if file=='serie' else '14 → 18') in L('.impact').inner_text()
 p.get_by_label('Algorithme').select_option('dijkstra')
 for link,method in [('D ↔ E','réparation locale'),('A ↔ B','recalcul complet'),('A ↔ E','aucun impact')]:
  p.get_by_label('Liaison modifiée').select_option(label=link)
  compare()
  assert method in L('.impact').inner_text()
 L('select:has(option[value=delay])').select_option('delay')
 L('form input[type=number]').fill('1')
 compare()
 assert '1 ms' in L('.impact').inner_text()
 p.get_by_label('Algorithme').select_option('kruskal')
 for cap,expected in [(0,0),(13999,0),(14000,2),(23999,2),(24000,4)]:
  p.get_by_label('Budget supplémentaire').fill(str(cap))
  compare()
  assert L('.measures strong').all_inner_texts()==['5 / 5',str(expected)+' / 4']
 click('Arbre de Kruskal')
 click('Valider l’arbre seul')
 p.get_by_label('Liaison modifiée').select_option(label='B ↔ C')
 compare()
 assert 'inaccessible' in L('.impact').inner_text()
 assert not errors,errors
 print('Tous les parcours automatisés ont réussi')
