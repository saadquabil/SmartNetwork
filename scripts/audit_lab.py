"""Parcours Edge du laboratoire. Utilise les services Compose, sans écriture en base."""
from pathlib import Path
import sys,json
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

sys.stdout.reconfigure(encoding='utf8')
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge')
    page=browser.new_page(viewport=dict(width=1440,height=960),device_scale_factor=.75)
    page.set_default_timeout(6000)
    errors=[]
    page.on('pageerror',lambda exc: errors.append(str(exc)))
    page.on('dialog',lambda dlg:dlg.accept())
    page.goto('http://127.0.0.1:5173')
    el=page.locator
    def click(name):
        page.get_by_role('button',name=name,exact=True).click()
    def compare():
        with page.expect_response('**/api/v1/simulate') as res:
            page.get_by_role('button',name='Comparer les méthodes').click()
        assert res.value.ok,res.value.text()
        el('.trace').wait_for()
        return res.value.json()
    def view(name,selector):
        if '--shots' in sys.argv:
            el(selector).screenshot(path='.venv/'+name+'.png')
    def mobile():
        page.set_viewport_size(dict(width=390,height=860))
        page.wait_for_timeout(200)
        assert page.evaluate('document.documentElement.scrollWidth')==390,page.evaluate('Array.from(document.querySelectorAll(".layout,.column,.box,main")).map(e=>[e.className,e.clientWidth])')
        page.set_viewport_size(dict(width=1440,height=960))
    click('Comparer les tailles')
    el('.benchTable').wait_for()
    assert el('.benchTable tbody tr').count()==3
    print(el('.benchTable').inner_text())
    click('Premier câble')
    assert 'recalcul complet' in el('.bench').inner_text()
    click('Hors trajet')
    assert 'aucun impact' in el('.bench').inner_text()
    click('Dernier câble')
    assert 'réparation locale' in el('.bench').inner_text()
    view('bench','.bench')
    mobile()
    for size in (10,50,100):
        if size==10:
            click('10 sites')
        else:
            page.get_by_label('Projets').select_option('sample:'+str(size))
        el('.project').evaluate('(e)=>e.blur()')
        page.wait_for_function("size=>document.querySelector('.project').value.endsWith(size+' sites')",arg=size)
        assert el('.netCanvas > svg circle').count()==2*size
        click('Carte')
        el('.leaflet-marker-icon').first.wait_for()
        assert el('.leaflet-marker-icon').count()==size
        click('Schéma')
        r=compare()
        assert r['rows'][-1]['value']==100>r['rows'][2]['value']
        click('Arbre obtenu')
        assert el('.trace path[stroke="#195dce"]').count()==size-1
        click('Avec secours')
        click('Premier câble')
        click('Lecture')
        page.wait_for_function("()=>+document.querySelector('.controls input').value>0")
        click('Pause')
        click('Étape précédente')
        click('Étape suivante')
        for mode in ['kruskal','dijkstra','flow']:
            if mode!='kruskal':
                page.get_by_label('Algorithme').select_option(mode)
                r=compare()
            study=r['study']
            print(size,mode,[i['value'] for i in r['rows']],study['work'])
            assert el('.advice').is_visible()
            if mode=='dijkstra':
                assert study['zone']==[str(size-1)]
                assert study['work'][1]<study['work'][0]
                click('Avant')
                assert el('.trace path[stroke="#195dce"]').count()==size-1
                click('Zone détectée')
                assert el('.trace circle[fill="#ffd587"]').count()==1
                click('Après')
                assert 'Trajet après' in el('.frame').inner_text()
            if mode=='flow':
                click('Coupe initiale')
                assert '7 Mbit/s' in el('.frame').inner_text()
                assert el('.trace path[stroke="#d04429"]').count()==2
                click('Coupe finale')
                assert '11 Mbit/s' in el('.frame').inner_text()
                assert study['work'][2]>study['work'][3]
            if size==100:mobile()
            click('Analyse comparative')
            assert el('.metrics tbody tr').count()==len(r['rows'])
            if mode!='dijkstra':
                click('Investissement')
                el('.js-plotly-plot').get_by_text('Investissement (DH)',exact=True).first.wait_for()
                page.get_by_label('Seuil de dépense').press('Home')
                assert '0 DH' in el('.curve .tools').inner_text()
                page.get_by_label('Seuil de dépense').press('End')
                assert el('.curve circle').count()==len(study['curve'])
            click('Temps médian')
            click('Résultat')
            if size==10:
                view(mode,'div.layout.analysis')
                with page.expect_download() as pdf:
                    click('Rapport PDF')
                body=' '.join(p.extract_text() for p in PdfReader(pdf.value.path()).pages)
                assert 'Corridor' in body and study['advice'][:10] in body
            if size==100:mobile()
            click('Simulations')
    page.get_by_label('Projets').select_option('')
    el('.stats').wait_for()
    click('Simulations')
    page.get_by_label('Budget supplémentaire').fill('96000')
    result=compare()
    assert result['study']['cost']==[0,44000,24000,24000,24000]
    assert '20000 DH' in el('.advice').inner_text()
    click('Analyse comparative')
    click('Investissement')
    view('economy','.analysis')
    click('Simulations')
    page.get_by_label('Budget supplémentaire').fill('0')
    assert compare()['study']['curve']==[[0,0]]
    click('Analyse comparative')
    assert el('.curve circle').count()==1
    assert not errors,errors
    print("Laboratoire validé dans Edge")
