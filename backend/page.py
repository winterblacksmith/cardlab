from pathlib import Path
def page():
    root=Path(__file__).parent
    read=lambda f:(root/f).read_text()
    s=read('index.html')
    js=read('holdem.js')+'\nconst foldLayers='+read('fold_net.json')+';\n'+read('infer.js')+'\n'+read('poker_ui.js')
    return s.replace('<button id="pk">Hold’em','<button id="holdTab">Hold’em</button><button id="pk">River lab').replace('<p id="err"',read('poker_view.html')+'<p id="err"').replace('</script></html>',js+'</script></html>')
