import functools,http.server,json,pathlib,threading
from playwright.sync_api import sync_playwright
root=pathlib.Path('/tmp/review-f33702/1de5d8cfd3e7/turning-mill--f33702--p12')
game=json.loads((root/'evidence/match-556.json').read_text())
lines=[]
for base in (0,8,16):
    for k in (0,2,4,6): lines.append([base+(k+d)%8 for d in (0,1,2)])
lines += [[k,k+8,k+16] for k in (1,3,5,7)]
board=[None]*24
hands=[9,9]; tokens=[2,2]; p=0; pending=False
def mills(owner):
    return {tuple(l) for l in lines if all(board[n]==owner for n in l)}
frames=[board[:]]
for step,a in enumerate(game['actions'],1):
    old=mills(p)
    if a['type']=='take':
        enemy=1-p; n=a['to']
        covered={i for l in mills(enemy) for i in l}
        assert pending and board[n]==enemy and (n not in covered or not any(board[i]==enemy and i not in covered for i in range(24)))
        board[n]=None;pending=False;p=enemy
    else:
        assert not pending
        if a['type']=='place':
            assert hands[p]>0 and board[a['to']] is None
            hands[p]-=1;board[a['to']]=p
        elif a['type']=='spin':
            assert hands==[0,0] and tokens[p]>0
            start=8*a['ring']; vals=board[start:start+8]
            for i,v in enumerate(vals):
                board[start+(i+a['dir'])%8]=v
            tokens[p]-=1
        else:
            x,y=a['from'],a['to']
            assert board[x]==p and board[y] is None
            assert board.count(p)==3 or any(x in l and y in l and abs(l.index(x)-l.index(y))==1 for l in lines)
            board[x]=None;board[y]=p
        pending=bool(mills(p)-old) and (1-p) in board
        if not pending:p=1-p
    frames.append(board[:])
print('independent replay',len(frames)-1,'actions; material',board.count(0),board.count(1),'tokens',tokens)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
with http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root)) as server,sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    url='http://127.0.0.1:'+str(server.server_port)
    page=browser.new_page(viewport={'width':1250,'height':810})
    page.goto(url)
    page.locator('#recordOpen').click()
    page.locator('#upload').set_input_files(root/'evidence/match-556.json')
    page.locator('#reviewBar').wait_for()
    for i,frame in enumerate(frames):
        if i in [0,16,26,45,67,91]:
            ui=page.locator('.node').evaluate_all('(els)=>els.map(e=>e.classList.contains("ivory")?0:e.classList.contains("cinder")?1:null)')
            assert ui==frame
        if i<len(frames)-1:page.locator('#next').click()
    print('shown terminal',page.locator('#toMove').inner_text())
    page.locator('#exitReview').click()
    page.reload()
    assert page.locator('#toMove').inner_text()=='Cinder wins'
    page.locator('#recordOpen').click()
    bad={**game,'actions':[*game['actions'],{'type':'place','to':1}]}
    page.locator('#upload').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':json.dumps(bad).encode()})
    page.locator('#importStatus').filter(has_text='Illegal action at step 92').wait_for()
    page.locator('[aria-label="Close move record"]').click()
    page.locator('#newOpen').click()
    page.locator('#opponent').select_option('bot')
    page.locator('#setup button').click()
    page.locator('[data-point="0"]').click()
    page.locator('#recordOpen').click()
    page.wait_for_function("JSON.parse(localStorage.getItem('turning-mill-table-v1')).book.actions.length>=2")
    shown=page.locator('#recordInfo').inner_text()
    with page.expect_download() as dl: page.locator('#export').click()
    exported=json.loads(pathlib.Path(dl.value.path()).read_text())
    print('bot turn during open record:',shown,'visible rows',page.locator('#history li').count(),'download actions',len(exported['actions']))
    mobile=browser.new_page(viewport={'width':360,'height':740},has_touch=True,is_mobile=True)
    mobile.goto(url)
    mobile.locator('[data-ring="1"]').tap();mobile.locator('#right').tap()
    assert mobile.locator('#tokenCount').inner_text()=='0 turn tokens'
    assert mobile.locator('.allowed').count()==6
    mobile.locator('[data-point="1"]').tap()
    assert mobile.locator('#toMove').inner_text()=='Ivory to capture'
    mobile.reload()
    mobile.locator('[data-point="10"]').tap()
    assert mobile.locator('#toMove').inner_text()=='Study solved'
    print('360 x 740 touch study, token debit, illegal target, pending reload and capture passed')
    browser.close();server.shutdown()
